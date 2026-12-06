// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
/** Largest reply to one live input request, including any line ending. */
export const MAX_INPUT_CHUNK_BYTES = 4096;

/** Own a fresh module worker for each compiled Logo application run. */
export class CompiledLogoRunner {
    #active = null;

    async run(input, {sha256, stdin, onInput, maxOutputBytes, onOutput} = {}) {
        if (this.#active) throw new Error('A compiled Logo application is already running');
        if (typeof sha256 !== 'string' || !/^[0-9a-f]{64}$/.test(sha256))
            throw new TypeError('Expected a lowercase SHA-256 digest of the application');
        if (!(input instanceof ArrayBuffer) && !(input instanceof Uint8Array))
            throw new TypeError('Expected application bytes as a Uint8Array or ArrayBuffer');
        if (stdin !== undefined && !(stdin instanceof Uint8Array)) throw new TypeError('stdin must be a Uint8Array');
        if (onInput !== undefined && typeof onInput !== 'function') throw new TypeError('onInput must be a function');
        if (onInput && stdin !== undefined) throw new TypeError('Supply either stdin or onInput');
        if (onInput && (!globalThis.crossOriginIsolated || typeof SharedArrayBuffer === 'undefined'))
            throw new Error('Live Logo input requires cross-origin isolation');
        if (onOutput !== undefined && typeof onOutput !== 'function') throw new TypeError('onOutput must be a function');

        // Transfer private snapshots so views, shared memory and caller edits
        // cannot change the bytes between digest verification and execution.
        const bytes = new Uint8Array(input instanceof ArrayBuffer ? new Uint8Array(input) : input);
        const inputBytes = onInput ? undefined : new Uint8Array(stdin);
        const inputMailbox = onInput ? new SharedArrayBuffer(Int32Array.BYTES_PER_ELEMENT + MAX_INPUT_CHUNK_BYTES) : undefined;
        const header = onInput ? new Int32Array(inputMailbox, 0, 1) : undefined;
        const payload = onInput ? new Uint8Array(inputMailbox, Int32Array.BYTES_PER_ELEMENT) : undefined;
        const worker = new Worker(new URL('./compiled_worker.mjs', import.meta.url), {type: 'module'});
        return new Promise((resolve, reject) => {
            const run = {worker, reject, inputController: onInput ? new AbortController() : null};
            this.#active = run;
            const fail = error => {
                if (this.#retire(run)) reject(error);
            };
            worker.onmessage = async ({data}) => {
                if (this.#active !== run) return;
                if (data.type === 'output') {
                    try { onOutput(data.fd, data.bytes); }
                    catch (error) { fail(error); }
                } else if (data.type === 'input' && onInput) {
                    try {
                        const chunk = await onInput(run.inputController.signal);
                        if (this.#active !== run) return;
                        if (chunk !== null) {
                            if (!(chunk instanceof Uint8Array)) throw new TypeError('onInput must return a Uint8Array or null');
                            if (!chunk.length || chunk.length > payload.length)
                                throw new RangeError(`Input chunk must contain 1 to ${payload.length} bytes`);
                            payload.set(chunk);
                        }
                        Atomics.store(header, 0, chunk === null ? -1 : chunk.length);
                        Atomics.notify(header, 0);
                    } catch (error) { fail(error); }
                } else if (data.type === 'done') {
                    this.#retire(run);
                    resolve(data.result);
                } else {
                    fail(new Error(data.message || 'Unexpected compiled Logo worker response'));
                }
            };
            worker.onerror = event => fail(new Error(event.message || 'Compiled Logo worker failed'));
            worker.onmessageerror = () => fail(new Error('Could not read the compiled Logo worker response'));
            try {
                const transfer = inputBytes ? [bytes.buffer, inputBytes.buffer] : [bytes.buffer];
                worker.postMessage({bytes, sha256, stdin: inputBytes, inputMailbox, maxOutputBytes, stream: !!onOutput}, transfer);
            } catch (error) { fail(error); }
        });
    }

    #retire(run) {
        if (this.#active !== run) return false;
        this.#active = null;
        run.worker.onmessage = run.worker.onerror = run.worker.onmessageerror = null;
        run.worker.terminate();
        run.inputController?.abort();
        return true;
    }

    stop() {
        const run = this.#active;
        if (!run) return false;
        this.#retire(run);
        run.reject(new DOMException('Compiled Logo application stopped', 'AbortError'));
        return true;
    }
}
