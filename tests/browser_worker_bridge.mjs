// Test-only adapter: execute the unchanged browser worker in a real Node thread.
// Node parentPort replaces WorkerGlobalScope messaging; file-only Responses
// replace same-origin HTTP. This is not a browser/CSP/DOM qualification.
import {parentPort, workerData} from 'node:worker_threads';
import {readFile, realpath} from 'node:fs/promises';
import {resolve, sep} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';

const root = await realpath(workerData.sourceDir);
const listeners = [], pending = [];
parentPort.on('message', data => {
  if (!listeners.length) pending.push(data);
  else for (const listener of listeners) listener({data});
});
globalThis.self = {
  postMessage: message => parentPort.postMessage(message),
  addEventListener(type, listener) {
    if (type !== 'message') throw new Error('Unsupported bridge event ' + type);
    listeners.push(listener);
    for (const data of pending.splice(0)) queueMicrotask(() => listener({data}));
  },
};
globalThis.fetch = async input => {
  const url = new URL(input);
  if (url.protocol !== 'file:') throw new Error('Thread qualification permits only local files');
  const path = fileURLToPath(url);
  if (!path.startsWith(root + sep)) throw new Error('Fetch outside the browser package');
  if (workerData.missingFiles?.includes(path.slice(root.length + 1))) return new Response('Missing fixture', {status: 404});
  try {
    const actual = await realpath(path);
    if (!actual.startsWith(root + sep)) throw new Error('Fetch symlink outside package');
    return new Response(await readFile(actual), {status: 200});
  } catch (error) {
    if (error.code === 'ENOENT') return new Response('Missing file', {status: 404});
    throw error;
  }
};
await import(pathToFileURL(resolve(root, 'worker.mjs')).href);
