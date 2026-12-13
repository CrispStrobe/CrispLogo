// Copyright 2026 CrispLogo contributors. See LICENSE (MIT).
self.onmessage = async ({data: {url, stdin, viewport}}) => {
    try {
        const {runLogo} = await import(url);
        let offset = 0;
        const entropy = new Uint32Array(1);
        const status = runLogo({
            viewport,
            readByte: () => offset < stdin.length ? stdin[offset++] : -1,
            randomU32: () => { crypto.getRandomValues(entropy); return entropy[0]; },
            write: value => self.postMessage({type: 'write', value}),
            diagnostic: value => self.postMessage({type: 'diagnostic', value}),
            turtle: value => self.postMessage({type: 'turtle', value})
        });
        self.postMessage({type: 'done', status});
    } catch (error) {
        self.postMessage({type: 'error', message: String(error?.message || error)});
    }
};
