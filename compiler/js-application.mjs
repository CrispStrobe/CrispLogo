// Copyright 2026 CrispLogo contributors. See LICENSE (MIT).
/** Run one trusted, exported Logo module at a time in a fresh browser worker. */
export class LogoApplicationRunner {
    #active = null;

    async run(moduleURL, onEvent, {stdin = new Uint8Array(), viewport} = {}) {
        if (this.#active) throw new Error('A Logo application is already running');
        if (onEvent !== undefined && typeof onEvent !== 'function')
            throw new TypeError('onEvent must be a function');
        if (!(stdin instanceof Uint8Array)) throw new TypeError('stdin must be a Uint8Array');
        const url = new URL(moduleURL, location.href);
        // Snapshot only the supplied view and leave the caller's buffer usable.
        const input = new Uint8Array(stdin);
        // Send only numeric dimensions. The module diagnoses an unknown
        // viewport at the first wrapped move, even for uncloneable inputs.
        const {width, height} = viewport ?? {};
        const size = Number.isInteger(width) && Number.isInteger(height) ? {width, height} : undefined;
        const worker = new Worker(new URL('./js-application-worker.mjs', import.meta.url), {type: 'module'});
        return new Promise((resolve, reject) => {
            const run = {worker, reject};
            this.#active = run;
            const fail = error => {
                if (this.#retire(run)) reject(error);
            };
            worker.onerror = event => fail(new Error(event.message || 'Logo worker failed'));
            worker.onmessageerror = () => fail(new Error('Unreadable Logo worker message'));
            worker.onmessage = ({data}) => {
                // An already queued message may arrive after Stop and immediate restart.
                if (this.#active !== run) return;
                switch (data.type) {
                case 'done':
                    this.#retire(run);
                    resolve(data.status);
                    break;
                case 'write': case 'diagnostic': case 'turtle':
                    try { onEvent?.(data); }
                    catch (error) { fail(error); }
                    break;
                default:
                    fail(new Error(data.message || 'Unexpected Logo worker response'));
                }
            };
            try { worker.postMessage({url: url.href, stdin: input, viewport: size}, [input.buffer]); }
            catch (error) { fail(error); }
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
        run.reject(new DOMException('Logo application stopped', 'AbortError'));
        return true;
    }
}
