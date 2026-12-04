// Copyright 2026 CrispStrobe contributors. SPDX-License-Identifier: MIT.
// From the repository root, pass the runtime/ directory of the extracted archive.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

if (!process.argv[2]) throw new Error('Usage: node replay.mjs /path/to/extracted/runtime');
const runtime = resolve(process.argv[2]);
const record = JSON.parse(await readFile(new URL('wasm.json', import.meta.url), 'utf8'));
async function verified(path, expected) {
  const bytes = await readFile(path);
  assert.equal(createHash('sha256').update(bytes).digest('hex'), expected, path);
  return bytes;
}
const loader = join(runtime, 'pico-logo.mjs');
await verified(loader, record.runtime.loaderSha256);
const wasmBinary = await verified(join(runtime, 'pico-logo.wasm'), record.runtime.moduleSha256);
const factory = (await import(pathToFileURL(loader).href)).default;
let current;
const module = await factory({
  wasmBinary,
  logoBegin() { current = {stdout: [], stderr: [], turtle: []}; },
  logoWrite(id, kind, bytes) { current[kind].push(Buffer.from(bytes)); return true; },
  logoTurtle(id, event) { current.turtle.push({...event}); return true; },
  logoEnd(result) { current.status = result.status; },
});
const limits = record.runtime.limits;
assert.equal(module._logo_wasm_create(limits.outputBytes, limits.polls, limits.elapsedMs, limits.turtleEvents), 1);
function allocate(text) {
  const bytes = Buffer.from(text);
  const pointer = module._malloc(bytes.length + 1);
  assert.ok(pointer);
  module.HEAPU8.set(bytes, pointer);
  module.HEAPU8[pointer + bytes.length] = 0;
  return [pointer, bytes.length];
}
function execute(text, input = '') {
  const s = allocate(text), i = allocate(input);
  try {
    const status = module._logo_wasm_eval(...s, ...i);
    assert.equal(status, current.status);
    return {status, stdout: Buffer.concat(current.stdout).toString('utf8'),
      stderr: Buffer.concat(current.stderr).toString('utf8'), turtle: current.turtle};
  } finally { module._free(s[0]); module._free(i[0]); }
}
function compare(result, expected, name) {
  for (const field of ['status', 'stdout', 'stderr']) assert.equal(result[field], expected[field], name+' '+field);
  console.log('PASS', name);
}
try {
  const parcel = (await verified(record.source.game, record.parcel.sha256)).toString('utf8');
  for (const row of record.parcel.observations) compare(execute(parcel, row.input), row, row.name);
  const startup = (await verified(record.source.startup, record.startup.sha256)).toString('utf8');
  compare(execute(startup+'\n'+record.startup.commands),record.startup,'startup text helpers');
  for (const row of record.startup.geometry) {
    const r = execute(startup+'\n'+row.source+'\n');
    assert.equal(r.status,0,r.stderr);
    const last = r.turtle.filter(event => event.type === 'turtle').at(-1);
    assert.ok(last,row.source);
    for (const field of ['x', 'y']) assert.ok(Math.abs(last[field]-row.endpoint[field]) < 0.01,row.source);
    assert.ok(Math.abs(((last.heading-row.endpoint.heading+540)%360)-180) < 0.01,row.source);
    console.log('PASS',row.source);
  }
  for (const row of record.programDefinitions) {
    const src = (await verified(row.path,row.sha256)).toString('utf8');
    compare(execute(src+'\n'+row.append),row,row.path+' definition');
    const helper = record.pureHelperCalls[row.path];
    if (helper) compare(execute(src+'\n'+helper.append),helper,row.path+' helper');
  }
} finally {
  assert.equal(module._logo_wasm_destroy(),1);
}
