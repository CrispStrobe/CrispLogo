// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
/** Execute a trusted, same-origin generated ES module in a fresh module worker. */
export class JavaScriptLogoRunner {
  #active = null;

  async run(moduleURL, {write, turtle, diagnostic} = {}) {
    if (this.#active) throw new Error('A JavaScript Logo application is already running');
    const url = new URL(moduleURL, globalThis.location.href);
    if (url.origin !== globalThis.location.origin) throw new TypeError('Expected a same-origin Logo module');
    const observers = {write, turtle, diagnostic};
    const enabled = Object.keys(observers).filter(key => observers[key] !== undefined);
    for (const key of enabled) {
      if (typeof observers[key] !== 'function') throw new TypeError(key + ' must be a function');
    }

    const worker = new Worker(new URL('./javascript_worker.mjs', import.meta.url), {type: 'module'});
    return new Promise((resolve, reject) => {
      this.#active = {worker, reject};
      const fail = error => {
        if (this.#retire(worker)) reject(error);
      };
      worker.onerror = event => fail(new Error(event.message || 'Logo worker failed'));
      worker.onmessageerror = () => fail(new Error('Could not read the Logo worker response'));
      worker.onmessage = ({data}) => {
        if (this.#active?.worker !== worker) return;
        if (data.type === 'done') {
          this.#retire(worker);
          resolve(data.status);
        } else if (enabled.includes(data.type)) {
          try { observers[data.type](data.value); }
          catch (error) { fail(error); }
        } else {
          fail(new Error(data.message || 'Unexpected Logo worker response'));
        }
      };
      try { worker.postMessage({url: url.href, enabled}); }
      catch (error) { fail(error); }
    });
  }

  #retire(worker) {
    if (this.#active?.worker !== worker) return false;
    this.#active = null;
    worker.onmessage = worker.onerror = worker.onmessageerror = null;
    worker.terminate();
    return true;
  }

  stop() {
    if (!this.#active) return false;
    const {worker, reject} = this.#active;
    this.#retire(worker);
    reject(new DOMException('Logo application stopped', 'AbortError'));
    return true;
  }
}
