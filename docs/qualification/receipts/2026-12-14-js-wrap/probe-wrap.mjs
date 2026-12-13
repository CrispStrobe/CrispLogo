// Copyright 2026 CrispLogo contributors. MIT; see LICENSE.
// Run from the checkout root after building the host preset.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
const compiler = 'build-host/logoc';
const traceHost = 'tests/fixtures/compiler/stars-trace-host.c';
const cc = process.env.CC || 'cc';
const seed = 0x8539f;
let state = seed;
function draw() {
  state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
  return state / 4294967296;
}
const sizes = [[1, 1], [1, 65535], [65535, 1], [2, 3], [13, 7],
  [8, 8], [320, 320], [65535, 65535], [5, 3], [1023, 768]];
for (let i = 0; i < 40; i++)
  sizes.push([1 + Math.floor(draw() * 65535), 1 + Math.floor(draw() * 65535)]);
const coords = [-1e9, 1e9, -0, 0, -1, 1, 2, -2, -32767, 32768, -0.0000001, 0.0000001, 0.99999999, -1.00000001];
for (let i = 0; i < 86; i++)
  coords.push(Math.fround((draw() * 2 - 1) * (draw() < 0.3 ? 1e9 : 32768)));
const number = n => Object.is(n, -0) ? '-0' : String(n);
let source = 'window ht rt 45 wrap\n';
for (let i = 0; i < coords.length; i++) {
  const mode = i % 7 === 0 ? 'window rt 30 ' : i % 5 === 0 ? 'wrap ' :
    i % 11 === 0 ? 'pu ' : i % 13 === 0 ? 'pd ' : '';
  source += mode + 'setpos [' + number(coords[i]) + ' ' + number(coords[coords.length - 1 - i]) + ']\n';
}
const cwd = mkdtempSync(join(tmpdir(), 'Logo JS wrap probe '));
const execute = (program, args) => execFileSync(program, args, {cwd, encoding: 'utf8', timeout: 60000});
try {
  const commands = [];
  writeFileSync(join(cwd, 'probe.lgo'), source);
  for (const [profile, file] of [['c99', 'probe.c'], ['js', 'probe.mjs']]) {
    const args = ['--target', profile, 'probe.lgo', '-o', file];
    commands.push([compiler, ...args]);
    execute(resolve(compiler), args);
  }
  const flags = ['-std=c99', '-DLOGO_NO_MAIN', '-include', 'probe.c'];
  const link = ['-lm', '-o', 'probe'];
  commands.push([cc, ...flags, traceHost, ...link], ['./probe', 'full-trace', 'WIDTH', 'HEIGHT']);
  execute(cc, [...flags, resolve(traceHost), ...link]);
  const {runLogo} = await import(pathToFileURL(join(cwd, 'probe.mjs')));
  const observations = [];
  let total = 0;
  for (const [width, height] of sizes) {
    const trace = execute(join(cwd, 'probe'), ['full-trace', String(width), String(height)]);
    const c99 = trace.trimEnd().split('\n').map(line => {
      const event = JSON.parse(line);
      // Nine significant digits round trip to the original C float.
      for (const key of ['x1', 'x2', 'y1', 'y2', 'heading']) event[key] = Math.fround(event[key]);
      return event;
    });
    const events = [], diagnostics = [];
    const status = runLogo({viewport: {width, height}, turtle: e => events.push(e),
      diagnostic: e => diagnostics.push(e)});
    assert.deepEqual([status, diagnostics], [0, []]);
    assert.equal(events.length, c99.length);
    for (const [i, e] of events.entries())
      assert.deepEqual(e, c99[i], 'viewport ' + width + 'x' + height + ', event ' + i);
    total += events.length;
    observations.push([width, height, events.length]);
  }
  console.log(JSON.stringify({
    schema: 'crisplogo-js-viewport-differential-v1',
    revision: execute('git', ['-C', process.cwd(), 'rev-parse', 'HEAD']).trim(),
    tree: execute('git', ['-C', process.cwd(), 'rev-parse', 'HEAD^{tree}']).trim(),
    node: process.version, cc: execute(cc, ['--version']).split('\n')[0],
    compilerSha256: sha256(readFileSync(compiler)), traceHostSha256: sha256(readFileSync(traceHost)),
    seed, sourceSha256: sha256(source), c99Sha256: sha256(readFileSync(join(cwd, 'probe.c'))),
    jsSha256: sha256(readFileSync(join(cwd, 'probe.mjs'))), commands,
    viewportCount: sizes.length, setposPerViewport: coords.length, totalEvents: total,
    exactBinary32Match: true, observationFields: ['width', 'height', 'events'], observations,
  }, null, 2));
} finally {
  rmSync(cwd, {recursive: true, force: true});
}
