// Copyright 2026 CrispLogo contributors. See LICENSE (MIT).
self.onmessage = async ({data: url}) => {
    try {
        const {runLogo} = await import(url);
        const status = runLogo({
            write: value => self.postMessage({type: 'write', value}),
            diagnostic: value => self.postMessage({type: 'diagnostic', value}),
            turtle: value => self.postMessage({type: 'turtle', value})
        });
        self.postMessage({type: 'done', status});
    } catch (error) {
        self.postMessage({type: 'error', message: String(error?.message || error)});
    }
};
