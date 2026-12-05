// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
/** Own a fresh module worker for each compiled Logo application run. */
export class CompiledLogoRunner {
    #active = null;

    async run(input, {sha256, stdin = new Uint8Array(), maxOutputBytes, onOutput} = {}) {
        if (this.#active) throw new Error('A compiled Logo application is already running');
        if (typeof sha256 !== 'string' || !/^[0-9a-f]{64}$/.test(sha256))
            throw new TypeError('Expected a lowercase SHA-256 digest of the application');
        if (!(input instanceof ArrayBuffer) && !(input instanceof Uint8Array))
            throw new TypeError('Expected application bytes as a Uint8Array or ArrayBuffer');
        if (!(stdin instanceof Uint8Array)) throw new TypeError('stdin must be a Uint8Array');
        if (onOutput !== undefined && typeof onOutput !== 'function') throw new TypeError('onOutput must be a function');

        // Transfer private snapshots so views, shared memory and caller edits
        // cannot change the bytes between digest verification and execution.
        const bytes = new Uint8Array(input instanceof ArrayBuffer ? new Uint8Array(input) : input);
        const inputBytes = new Uint8Array(stdin);
        const worker = new Worker(new URL('./compiled_worker.mjs', import.meta.url), {type: 'module'});
        return new Promise((resolve, reject) => {
            const run = {worker, reject};
            this.#active = run;
            const fail = error => {
                if (this.#retire(run)) reject(error);
            };
            worker.onmessage = ({data}) => {
                if (this.#active !== run) return;
                if (data.type === 'output') {
                    try { onOutput(data.fd, data.bytes); }
                    catch (error) { fail(error); }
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
                worker.postMessage({bytes, sha256, stdin: inputBytes, maxOutputBytes, stream: !!onOutput},
                    [bytes.buffer, inputBytes.buffer]);
            } catch (error) { fail(error); }
        });
    }

    #retire(run) {
        if (this.#active !== run) return false;
        this.#active = null;
        run.worker.onmessage = run.worker.onerror = run.worker.onmessageerror = null;
        run.worker.terminate();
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
