// Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
// Supply a Wasm BufferSource or compiled module. Each call creates a fresh instance.
// _start runs synchronously. Use a caller-owned worker that can be terminated for Stop.
export async function runCompiledLogo(input, {maxOutputBytes = 1024 * 1024} = {}) {
    if (!Number.isSafeInteger(maxOutputBytes) || maxOutputBytes < 0)
        throw new RangeError('maxOutputBytes must be a nonnegative safe integer');
    const module = input instanceof WebAssembly.Module ? input : await WebAssembly.compile(input);
    const streams = new Map([1, 2].map(fd =>
        [fd, {data: new Uint8Array(0), used: 0, closed: false}]));
    const EBADF = 8, EFAULT = 21, EOVERFLOW = 61, ESPIPE = 70;
    let memory;
    let total = 0;
    let status = 0;
    const exited = Symbol('proc_exit');
    let outputError;

    const wasi = {
        fd_write(fd, iovPointer, iovCount, writtenPointer) {
            const stream = streams.get(fd);
            if (!stream || stream.closed) return EBADF;
            if (!memory) throw new Error('fd_write called before the application entry point');
            const bytes = new Uint8Array(memory.buffer);
            const view = new DataView(bytes.buffer);
            const iov = iovPointer >>> 0, count = iovCount >>> 0, written = writtenPointer >>> 0;
            if (written + 4 > bytes.length || iov + count * 8 > bytes.length) return EFAULT;

            // Check the complete scatter/gather write before capturing any output.
            let size = 0;
            for (let i = 0; i < count; i++) {
                const offset = iov + i * 8;
                const from = view.getUint32(offset, true);
                const length = view.getUint32(offset + 4, true);
                if (from + length > bytes.length) return EFAULT;
                size += length;
            }
            if (size > maxOutputBytes - total) {
                outputError = new RangeError('Compiled Logo output limit exceeded');
                throw outputError;
            }
            if (size > 0xffffffff) return EOVERFLOW; // WASI32 nwritten is a u32.
            const needed = stream.used + size;
            if (needed > stream.data.length) {
                const capacity = Math.min(maxOutputBytes, Math.max(needed, 256, 2 * stream.data.length));
                const next = new Uint8Array(capacity);
                next.set(stream.data);
                stream.data = next;
            }
            for (let i = 0; i < count; i++) {
                const offset = iov + i * 8;
                const from = view.getUint32(offset, true);
                const length = view.getUint32(offset + 4, true);
                stream.data.set(bytes.subarray(from, from + length), stream.used);
                stream.used += length;
            }
            view.setUint32(written, size, true);
            total += size;
            return 0;
        },
        fd_close(fd) {
            const stream = streams.get(fd);
            if (!stream || stream.closed) return EBADF;
            stream.closed = true;
            return 0;
        },
        fd_seek(fd) {
            const stream = streams.get(fd);
            return stream && !stream.closed ? ESPIPE : EBADF;
        },
        proc_exit(code) {
            status = code >>> 0;
            throw exited;
        }
    };
    for (const imp of WebAssembly.Module.imports(module)) {
        if (imp.kind !== 'function' || imp.module !== 'wasi_snapshot_preview1' ||
            !Object.hasOwn(wasi, imp.name))
            throw new Error('Unsupported application import: ' + imp.module + '.' + imp.name);
    }

    const instance = await WebAssembly.instantiate(module, {wasi_snapshot_preview1: wasi});
    memory = instance.exports.memory;
    if (!(memory instanceof WebAssembly.Memory) || typeof instance.exports._start !== 'function')
        throw new Error('Compiled application must export memory and _start');
    try {
        instance.exports._start();
    } catch (error) {
        if (error !== exited) throw error;
    }
    if (outputError) throw outputError;
    const result = fd => streams.get(fd).data.slice(0, streams.get(fd).used);
    return {status, stdout: result(1), stderr: result(2)};
}
