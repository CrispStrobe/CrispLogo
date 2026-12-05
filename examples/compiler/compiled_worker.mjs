// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
import {runCompiledLogo} from './browser_wasi.mjs';

function mailboxReader(mailbox) {
    if (typeof SharedArrayBuffer === 'undefined' || !(mailbox instanceof SharedArrayBuffer) ||
        mailbox.byteLength <= 4) throw new TypeError('Invalid compiled Logo input mailbox');
    const header = new Int32Array(mailbox, 0, 1);
    const payload = new Uint8Array(mailbox, 4);
    return () => {
        Atomics.store(header, 0, 0);
        self.postMessage({type: 'input'});
        let length;
        while ((length = Atomics.load(header, 0)) === 0) Atomics.wait(header, 0, 0);
        if (length === -1) return new Uint8Array();
        if (length < 0 || length > payload.length) throw new RangeError('Invalid compiled Logo input length');
        return payload.subarray(0, length);
    };
}

self.onmessage = async ({data: {bytes, sha256, stdin, inputMailbox, maxOutputBytes, stream}}) => {
    try {
        const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
        const hex = Array.from(digest, byte => byte.toString(16).padStart(2, '0')).join('');
        if (hex !== sha256) throw new Error('Compiled Logo application SHA-256 mismatch');
        const onOutput = stream ? (fd, chunk) =>
            self.postMessage({type: 'output', fd, bytes: chunk}, [chunk.buffer]) : undefined;
        const readInput = inputMailbox === undefined ? undefined : mailboxReader(inputMailbox);
        const result = await runCompiledLogo(bytes, {stdin, readInput, maxOutputBytes, onOutput});
        self.postMessage({type: 'done', result}, [result.stdout.buffer, result.stderr.buffer]);
    } catch (error) {
        self.postMessage({type: 'error', message: String(error.message || error)});
    }
};
