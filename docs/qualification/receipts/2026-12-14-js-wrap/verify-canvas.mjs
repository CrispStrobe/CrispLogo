// Copyright 2026 CrispLogo contributors. MIT; see LICENSE.
// Run from the checkout root after building the host and tests presets.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdtempSync, readFileSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import {pathToFileURL} from 'node:url';

const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
const compiler = 'build-host/logoc', oracle = 'build-tests/tests/wrap_oracle';
const viewport = {width: 320, height: 320};
const archive = 'docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip';
const extract = ['python3', '-c',
  'import sys,zipfile; sys.stdout.buffer.write(zipfile.ZipFile(sys.argv[1]).read("samples/stars"))', archive];
const definition = execFileSync(extract[0], extract.slice(1));
assert.deepEqual(definition, readFileSync('logo/samples/stars'));
const invocation = '\n(rerandom 42)\nstars\n';
const inputs = [
  ['stars', Buffer.concat([definition, Buffer.from(invocation)]), 250],
  ['wrap-viewport', readFileSync('tests/fixtures/compiler/wrap-viewport.lgo'), 5],
];

const report = {
  schema: 'crisplogo-js-viewport-canvas-v1',
  revision: execFileSync('git', ['rev-parse', 'HEAD'], {encoding: 'utf8'}).trim(),
  tree: execFileSync('git', ['rev-parse', 'HEAD^{tree}'], {encoding: 'utf8'}).trim(),
  node: process.version,
  compiler: {path: compiler, sha256: sha256(readFileSync(compiler))},
  oracle: {path: oracle, sha256: sha256(readFileSync(oracle))},
  stars: {extract, archiveSha256: sha256(readFileSync(archive)), definitionSha256: sha256(definition),
    matches: 'logo/samples/stars', invocation},
  viewport, cases: {},
};

const cwd = mkdtempSync(join(tmpdir(), 'Logo JS canvas '));
try {
  for (const [name, source, expectedLines] of inputs) {
    const filename = name + '.lgo', output = name + '.mjs';
    const args = ['--target', 'js', filename, '-o', output];
    writeFileSync(join(cwd, filename), source);
    execFileSync(resolve(compiler), args, {cwd, timeout: 60000});
    const {runLogo} = await import(pathToFileURL(join(cwd, output)));
    const commands = [], events = {}, diagnostics = [];
    const status = runLogo({
      viewport,
      write: text => assert.fail('Unexpected console output ' + text),
      diagnostic: error => diagnostics.push(error),
      turtle(e) {
        events[e.kind] = (events[e.kind] || 0) + 1;
        if (e.kind === 'line')
          commands.push(['line', e.x1, e.y1, e.x2, e.y2, e.pen_colour].join(' '));
        else if (['clear', 'window', 'wrap'].includes(e.kind))
          commands.push(e.kind);
      },
    });
    assert.deepEqual([status, diagnostics, events.line], [0, [], expectedLines]);
    const strokes = commands.join('\n') + '\n';
    const device = execFileSync(resolve(oracle), [], {cwd, input: source, timeout: 60000});
    const raster = execFileSync(resolve(oracle), ['--raster'], {cwd, input: strokes, timeout: 60000});
    // The interpreter emits pose records too. Preserve its ink bytes including line endings.
    const runs = device.toString('ascii').match(/^ink .*\n/gm);
    assert.ok(runs?.length);
    const ink = Buffer.from(runs.join(''), 'ascii');
    assert.deepEqual(ink, raster);
    const pixels = runs.reduce((total, run) => {
      const [, , x1, x2] = run.split(' ');
      return total + Number(x2) - Number(x1) + 1;
    }, 0);
    report.cases[name] = {
      source: filename, sourceSha256: sha256(source),
      compile: [compiler, ...args], moduleSha256: sha256(readFileSync(join(cwd, output))),
      status, diagnostics, events, commands: commands.length, commandsSha256: sha256(strokes),
      interpreter: {command: [oracle], stdin: filename, stdoutSha256: sha256(device),
        inkSha256: sha256(ink)},
      raster: {command: [oracle, '--raster'], stdin: 'emitted clear/window/wrap/line commands',
        inkSha256: sha256(raster)},
      inkRuns: runs.length, paintedPixels: pixels, inkBytes: ink.length, identical: true,
    };
  }
  console.log(JSON.stringify(report, null, 2));
} finally {
  rmSync(cwd, {recursive: true, force: true});
}
