// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
self.onmessage = async ({data: {url, enabled}}) => {
  try {
    const {run} = await import(url);
    const host = {};
    for (const type of enabled) {
      host[type] = value => {
        self.postMessage({type, value});
        return true;
      };
    }
    self.postMessage({type: 'done', status: run(host)});
  } catch (error) {
    self.postMessage({type: 'error', message: String(error.message || error)});
  }
};
