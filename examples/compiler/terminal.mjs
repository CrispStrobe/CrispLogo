// Copyright 2026 CrispLogo contributors. MIT; see LICENSE.
import {CompiledLogoRunner, MAX_INPUT_CHUNK_BYTES} from './compiled_runner.mjs';

const byId = id => document.getElementById(id);
const application = byId('application'), digest = byId('sha256');
const run = byId('run'), stop = byId('stop');
const output = byId('output'), status = byId('status');
const reply = byId('reply'), send = byId('send'), eof = byId('eof');
const runner = new CompiledLogoRunner();
const encoder = new TextEncoder();
let finishInput;

function readLine(signal) {
    signal.throwIfAborted();
    return new Promise(resolve => {
        const abort = () => finishInput(null);
        finishInput = bytes => {
            signal.removeEventListener('abort', abort);
            finishInput = undefined;
            reply.disabled = send.disabled = eof.disabled = true;
            reply.value = '';
            status.textContent = 'Running';
            resolve(bytes);
        };
        signal.addEventListener('abort', abort, {once: true});
        status.textContent = 'Waiting for input';
        reply.disabled = send.disabled = eof.disabled = false;
        reply.focus();
    });
}

byId('keyboard').addEventListener('submit', event => {
    event.preventDefault();
    if (!finishInput) return;
    // Reserve the final byte for LF. Keep the pending read open on overflow.
    const bytes = new Uint8Array(MAX_INPUT_CHUNK_BYTES);
    const {read, written} = encoder.encodeInto(reply.value, bytes.subarray(0, -1));
    if (read < reply.value.length) {
        status.textContent = 'Reply exceeds ' + (MAX_INPUT_CHUNK_BYTES - 1) + ' UTF-8 bytes. Shorten it and send again.';
        reply.focus();
        return;
    }
    bytes[written] = 10;
    finishInput(bytes.subarray(0, written + 1));
});
eof.addEventListener('click', () => finishInput?.(null));
stop.addEventListener('click', () => runner.stop());

byId('program').addEventListener('submit', async event => {
    event.preventDefault();
    if (run.disabled) return;
    run.disabled = application.disabled = digest.disabled = true;
    const text = document.createTextNode('');
    output.replaceChildren(text);
    const streams = {1: new TextDecoder(), 2: new TextDecoder()};
    status.textContent = 'Loading';
    try {
        const bytes = await application.files[0].arrayBuffer();
        stop.disabled = false;
        status.textContent = 'Running';
        const result = await runner.run(bytes, {
            sha256: digest.value.toLowerCase(),
            onInput: readLine,
            onOutput(fd, chunk) {
                const atBottom = output.scrollHeight - output.scrollTop - output.clientHeight <= 2;
                text.appendData(streams[fd].decode(chunk, {stream: true}));
                if (atBottom) output.scrollTop = output.scrollHeight;
            }
        });
        status.textContent = 'Finished with status ' + result.status;
    } catch (error) {
        status.textContent = error.name === 'AbortError' ? 'Stopped' : error.message;
    } finally {
        for (const decoder of Object.values(streams)) text.appendData(decoder.decode());
        stop.disabled = true;
        run.disabled = application.disabled = digest.disabled = false;
    }
});

run.disabled = false;
