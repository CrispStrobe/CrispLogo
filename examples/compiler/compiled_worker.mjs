// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
import {runCompiledLogo} from './browser_wasi.mjs';

self.onmessage = async ({data: {bytes, sha256, stdin, maxOutputBytes, stream}}) => {
    try {
        const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
        const hex = Array.from(digest, byte => byte.toString(16).padStart(2, '0')).join('');
        if (hex !== sha256) throw new Error('Compiled Logo application SHA-256 mismatch');
        const onOutput = stream ? (fd, chunk) =>
            self.postMessage({type: 'output', fd, bytes: chunk}, [chunk.buffer]) : undefined;
        const result = await runCompiledLogo(bytes, {stdin, maxOutputBytes, onOutput});
        self.postMessage({type: 'done', result}, [result.stdout.buffer, result.stderr.buffer]);
    } catch (error) {
        self.postMessage({type: 'error', message: String(error.message || error)});
    }
};
