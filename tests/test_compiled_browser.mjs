// Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
// Run standalone compiled applications in a browser worker and render their actual SVGs.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import {createServer} from 'node:http';
import {dirname, join} from 'node:path';
import {parseArgs} from 'node:util';
import {exerciseCompiledWorker} from './compiled_worker_lifecycle.mjs';
import {checkInputIsolation, replayLiveTerminal, exerciseLiveInput} from './compiled_terminal.mjs';

const {values} = parseArgs({options: {
  modules: {type: 'string'}, engine: {type: 'string', default: 'chromium'},
  browser: {type: 'string'}, report: {type: 'string'}
}});
if (!values.modules || !['chromium', 'firefox', 'webkit'].includes(values.engine)) {
  throw Error('Use --modules DIR [--engine chromium|firefox|webkit] [--browser EXECUTABLE] [--report FILE]');
}
const consoleCases = {
  'terminal-readword': [0, 'true\ntrue\n', ''],
  'archived-hello': [0, 'Hello from Pico Logo\n', ''],
  'literal-lists': [0, 'Words [007 :ref] "099 []\n\ntrue\nfalse\n', ''],
  'computed-lists': [0, await readFile(new URL('./fixtures/compiler/computed-lists.stdout', import.meta.url), 'utf8'), ''],
  'word-member': [0, await readFile(new URL('./fixtures/compiler/word-member.stdout', import.meta.url), 'utf8'), ''],
  'pfs-parent': [0, await readFile(new URL('./fixtures/compiler/pfs-parent.stdout', import.meta.url), 'utf8'), ''],
  'pfs-ext': [0, await readFile(new URL('./fixtures/compiler/pfs-ext.stdout', import.meta.url), 'utf8'), ''],
  'pfs-mime': [0, await readFile(new URL('./fixtures/compiler/pfs-mime.stdout', import.meta.url), 'utf8'), ''],
  'bar-word': [0, await readFile(new URL('./fixtures/compiler/bar-word.stdout', import.meta.url), 'utf8'), ''],
  'pfs-page': [0, await readFile(new URL('./fixtures/compiler/pfs-page.stdout', import.meta.url), 'utf8'), ''],
  'page-literal-boundary': [0, await readFile(new URL('./fixtures/compiler/page-literal-boundary.stdout', import.meta.url), 'utf8'), ''],
  'pfs-ext-depth': [1, 'start\n', 'program.lgo:6:6: Too many nested operations in pfs.ext\n'],
  'pfs-ext-cancel': [0, 'cancelled\nrestarted\n', ''],
  'archived-parcel-prompts': [0, 'Four parcels weigh 2 3 4 5. Balance the two shelves.\n' +
    [2, 3, 4, 5].map(n => `Parcel weight ${n} Choose blue or gold.\n`).join(''), ''],
  'semantics': [0, '5\n90\n0\n-1\n120\n9\n3\ndone\n', ''],
  'predicates': [0, '3\ntrue\n9\nfalse\ntrue\nfalse\ntrue\nfalse\ntrue\nfalse\ntrue\nfalse\n3\n4\ntrue\nfalse\ntrue\nfalse\n', ''],
  'parcel-block': [0, '1\n2\n3\n4\n7\nDelivery ended.\n', ''],
  'item': [0, '2\n003\nblue [gold]\n\nO\n2\n6\ngold\ntrue\ntrue\nfalse\ntrue\n6\n', ''],
  'boundary-n': [0, '0\n1n2147483648\n0\n1\n', ''],
  'boundary-item': [1, 'before\n', "program.lgo:2:7: ItEm doesn't like 2147483648 as input\n"],
  'block-runtime-error': [1, '1\n2\n', "program.lgo:5:15: Can't divide by zero in weigh\n"],
  'runtime-error': [1, 'before\n', "program.lgo:2:9: Can't divide by zero\n"],
  'cancel-restart': [0, 'start\nstart\ndone\n', '']
};
// UTF-8 source literals still produce Logo byte words. Operations such as
// FIRST and REVERSE may split an encoding, so observe these fixtures as bytes.
const byteCases = {};
for (const name of ['pfs-script', 'utf8-word', 'pfs-rows']) {
  byteCases[name] = [0, Array.from(await readFile(new URL(
    './fixtures/compiler/' + name + '.stdout', import.meta.url))), []];
}
const byteInputCases = JSON.parse(await readFile(new URL(
  './fixtures/compiler/pfs-rows-boundaries.json', import.meta.url), 'utf8')).map(test => ({
  name: test.name, stdin: new TextEncoder().encode(test.stdin),
  expected: [test.status, Array.from(Buffer.from(test.stdout)),
    Array.from(Buffer.from(test.diagnostic ?
      `program.lgo:${test.diagnostic.line}:${test.diagnostic.column}: ${test.diagnostic.cause}\n` : ''))]
}));
async function fixture(name) {
  return JSON.parse(await readFile(new URL('./fixtures/compiler/' + name, import.meta.url), 'utf8'));
}
const drawings = {
  'archived-square': {
    segments: [[0,0,0,80],[0,80,80,80],[80,80,80,0],[80,0,0,0]], console: 'Square complete\n',
    ink: [[320,200],[360,160],[400,200],[360,240]], blank: [[360,200],[420,200]]
  },
  'wrap-viewport': {...await fixture('svg-wrap-viewport.json'), console: ''},
  'turtle-reset': {segments: (await fixture('turtle-reset.json')).visible_segments, console: '',
    ink: [[320,236]], blank: [[325,235]]},
  'turtle-svg': {segments: (await fixture('squares-trace.json')).segments, console: '',
    ink: [[380,230],[400,230]], blank: [[390,219]]}
};
// The Node/WASI replay has checked each edge and palette index against the
// seeded interpreter fixture. Compare the complete SVG from the same module.
const starsSVG = await readFile(join(values.modules, 'archived-stars.svg'), 'utf8');
const parcelScenarios = await fixture('parcel-transcripts.json');

// The normal ES module runs inside a dedicated worker. Overall deadlines belong to its parent.
async function workerMessage({data}) {
  try {
    const {runCompiledLogo} = await import('./browser_wasi.mjs');
    const bytes = new Uint8Array(await (await fetch('./' + data.name + '.wasm')).arrayBuffer());
    async function observe(input, options) {
      const {status, stdout, stderr} = await runCompiledLogo(input, options);
      if (!(stdout instanceof Uint8Array) || !(stderr instanceof Uint8Array)) throw Error('Expected byte streams');
      if (data.mode === 'bytes') return [status, Array.from(stdout), Array.from(stderr)];
      const decoder = new TextDecoder('utf-8', {fatal: true});
      return [status, decoder.decode(stdout), decoder.decode(stderr)];
    }
    if (data.mode === 'repeat') {
      const module = await WebAssembly.compile(bytes);
      postMessage({value: [await observe(module), await observe(module)]});
    } else if (data.mode === 'imports') {
      // Keep the executable intact apart from the WASI namespace. This module
      // compiles and still exports its real memory and _start entry point.
      const namespace = new TextEncoder().encode('wasi_snapshot_preview1');
      const index = bytes.findIndex((_, start) => namespace.every((b, i) => bytes[start+i] === b));
      if (index < 0) throw Error('Fixture has no WASI namespace');
      bytes[index + namespace.length - 1] = 88;
      const module = await WebAssembly.compile(bytes);
      postMessage({value: await observe(module)});
    } else {
      postMessage({value: await observe(bytes, data.options)});
    }
  } catch (error) {
    postMessage({error: String(error.message || error)});
  }
}

const assets = new Map([
  ['/', ['text/html', '<!doctype html><title>Compiled Logo browser test</title>']],
  ['/run.mjs', ['text/javascript', 'self.onmessage = ' + workerMessage.toString()]]
]);
for (const name of ['browser_wasi.mjs', 'compiled_runner.mjs', 'compiled_worker.mjs', 'terminal.mjs']) {
  assets.set('/' + name, ['text/javascript', await readFile(new URL('../examples/compiler/' + name, import.meta.url))]);
}
for (const [name, mime] of [['terminal.html', 'text/html'], ['terminal.css', 'text/css']]) {
  assets.set('/' + name, [mime, await readFile(new URL('../examples/compiler/' + name, import.meta.url))]);
}
assets.set('/isolated', assets.get('/'));
const report = {engine: values.engine, modules: {}, drawings: {}, parcel: {}};
for (const name of [...Object.keys(consoleCases), ...Object.keys(byteCases), ...byteInputCases.map(test => test.name),
  ...Object.keys(drawings), 'archived-stars', 'archived-parcel', 'occupied-loop']) {
  const bytes = await readFile(join(values.modules, name + '.wasm'));
  assets.set('/' + name + '.wasm', ['application/wasm', bytes]);
  report.modules[name] = {bytes: bytes.length, sha256: createHash('sha256').update(bytes).digest('hex')};
}
assets.set('/fd-read-probe.wasm', ['application/wasm',
  await readFile(join(values.modules, 'browser-probes', 'fd-read.wasm'))]);
const liveProbe = await readFile(join(values.modules, 'browser-probes', 'live-input.wasm'));
assets.set('/live-input.wasm', ['application/wasm', liveProbe]);
const liveProbeHash = createHash('sha256').update(liveProbe).digest('hex');
const playwright = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');
const browser = await playwright[values.engine].launch({headless: true, executablePath: values.browser});
const server = createServer((request, response) => {
  const asset = assets.get(request.url);
  // Keep the original scripted-input page unisolated. The terminal and its
  // worker receive the same cross-origin isolation headers as the example server.
  if (request.url !== '/') {
    response.setHeader('Cross-Origin-Opener-Policy', 'same-origin');
    response.setHeader('Cross-Origin-Embedder-Policy', 'require-corp');
  }
  response.writeHead(asset ? 200 : 404, {'Content-Type': asset?.[0] || 'text/plain'});
  response.end(asset?.[1]);
});
try {
  await new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(0, '127.0.0.1', resolve);
  });
  report.version = browser.version();
  const context = await browser.newContext({serviceWorkers: 'block'});
  const page = await context.newPage();
  await page.goto('http://127.0.0.1:' + server.address().port);
  // One owned worker handles all calls, including the run following rejection.
  await page.evaluate(() => { globalThis.logoWorker = new Worker('./run.mjs', {type: 'module'}); });
  const run = (name, mode, options) => page.evaluate(request => new Promise((resolve, reject) => {
    const worker = globalThis.logoWorker;
    const timer = setTimeout(() => { worker.terminate(); reject(Error('Wasm worker timed out')); }, 10000);
    worker.onerror = e => { clearTimeout(timer); reject(Error(e.message)); };
    worker.onmessage = e => { clearTimeout(timer); resolve(e.data); };
    worker.postMessage(request);
  }), {name, mode, options});
  for (const [name, expected] of Object.entries(consoleCases)) {
    assert.deepEqual(await run(name), {value: expected}, name);
  }
  for (const [name, expected] of Object.entries(byteCases)) {
    for (let replay = 0; replay < 2; replay++) {
      assert.deepEqual(await run(name, 'bytes'), {value: expected}, `${name} byte replay ${replay}`);
    }
  }
  for (const {name, stdin, expected} of byteInputCases) {
    assert.deepEqual(await run(name, 'bytes', {stdin}), {value: expected}, name);
  }
  for (const {name, stdin, stdout} of parcelScenarios) {
    const observed = await run('archived-parcel', 'scripted', {stdin: new TextEncoder().encode(stdin)});
    assert.deepEqual(observed, {value: [0, stdout, '']}, name);
    report.parcel[name] = {stdout: observed.value[1], status: observed.value[0]};
  }
  assert.deepEqual(await run('fd-read-probe', 'scripted', {stdin: Uint8Array.of(0, 0x81, 0x42, 0xf0, 0x99)}),
    {value: [0, '', '']}, 'WASI stdin short read, I/O vectors, descriptors and EOF');
  assert.match((await run('archived-parcel', 'scripted', {stdin: 'blue'})).error || '', /Uint8Array/);
  for (const name of ['predicates', 'computed-lists']) {
    assert.deepEqual(await run(name, 'repeat'), {value: [consoleCases[name], consoleCases[name]]}, name);
  }
  let squareSVG;
  for (const [name, expected] of Object.entries(drawings)) {
    const response = await run(name);
    assert.ok(!response.error, response.error);
    const [status, svg, stderr] = response.value;
    assert.equal(status, 0, name);
    assert.equal(stderr, expected.console, name);
    const display = await page.evaluate(async ({svg, ink, blank}) => {
      const root = new DOMParser().parseFromString(svg, 'image/svg+xml').documentElement;
      if (root.namespaceURI !== 'http://www.w3.org/2000/svg' || root.localName !== 'svg' ||
          root.getAttribute('viewBox') !== '0 0 640 480' || root.children.length !== 1) throw Error('Invalid SVG');
      const group = root.firstElementChild;
      if (group.localName !== 'g' || group.getAttribute('transform') !== 'translate(320 240) scale(1 -1)') {
        throw Error('Unexpected turtle coordinate system');
      }
      const segments = [...group.children].map(line => {
        if (line.localName !== 'line') throw Error('Unexpected drawing element');
        return ['x1','y1','x2','y2'].map(k => parseFloat(line.getAttribute(k)));
      });
      root.setAttribute('width', '640');
      root.setAttribute('height', '480');
      const image = new Image();
      image.src = 'data:image/svg+xml,' + encodeURIComponent(new XMLSerializer().serializeToString(root));
      await image.decode();
      const canvas = document.createElement('canvas');
      canvas.width = 640; canvas.height = 480;
      document.body.replaceChildren(canvas);
      const ctx = canvas.getContext('2d', {willReadFrequently: true});
      ctx.drawImage(image, 0, 0);
      const alpha = ([x,y]) => ctx.getImageData(x, y, 1, 1).data[3];
      return {segments, ink: ink.map(alpha), blank: blank.map(alpha)};
    }, {svg, ink: expected.ink, blank: expected.blank});
    assert.equal(display.segments.length, expected.segments.length, name);
    display.segments.forEach((line, i) => line.forEach((n, j) => {
      assert.ok(Math.abs(n - expected.segments[i][j]) <= 0.0001, name + ' segment ' + i);
    }));
    assert.ok(display.ink.every(a => a > 0) && display.blank.every(a => a === 0), name + ' pixels');
    report.drawings[name] = display;
    if (name === 'archived-square') squareSVG = svg;
  }
  const stars = await run('archived-stars');
  assert.deepEqual(stars, {value: [0, starsSVG, '']}, 'seeded stars SVG matches Node/WASI');
  // Sample the midpoint of the first vertical edge on two stars, plus a
  // background corner. Edge antialiasing varies among browser engines.
  const pixels = await page.evaluate(async svg => {
    const image = new Image();
    const root = new DOMParser().parseFromString(svg, 'image/svg+xml').documentElement;
    root.setAttribute('width', '640');
    root.setAttribute('height', '480');
    image.src = 'data:image/svg+xml,' + encodeURIComponent(new XMLSerializer().serializeToString(root));
    await image.decode();
    const canvas = document.createElement('canvas');
    canvas.width = 640;
    canvas.height = 480;
    const ctx = canvas.getContext('2d', {willReadFrequently: true});
    ctx.drawImage(image, 0, 0);
    return [[320,230], [246,221], [2,2]].map(([x,y]) => [...ctx.getImageData(x,y,1,1).data]);
  }, starsSVG);
  const [white, orange, background] = pixels;
  assert.ok(white[0] > 0 && white[0] === white[1] && white[1] === white[2] && white[3] === 255);
  assert.ok(orange[0] > orange[1] && orange[1] > orange[2] && orange[3] === 255);
  assert.deepEqual(background, [0,0,0,255]);
  report.drawings['archived-stars'] = {edges: 250, pixels, svgSha256: createHash('sha256').update(starsSVG).digest('hex')};
  const errorCase = consoleCases['runtime-error'];
  const budget = Buffer.byteLength(errorCase[1]) + Buffer.byteLength(errorCase[2]);
  assert.deepEqual(await run('runtime-error', 'bounded', {maxOutputBytes: budget}), {value: errorCase});
  assert.match((await run('runtime-error', 'bounded', {maxOutputBytes: budget - 1})).error || '', /output|byte|budget/i);
  assert.match((await run('archived-hello', 'imports')).error || '', /import|namespace/i);
  assert.deepEqual(await run('archived-hello'), {value: consoleCases['archived-hello']});
  await page.evaluate(() => globalThis.logoWorker.terminate());
  report.workerLifecycle = await page.evaluate(exerciseCompiledWorker, {modules: report.modules, squareSVG,
    balanced: parcelScenarios.find(s => s.name === 'balanced'), eof: parcelScenarios.find(s => s.name === 'eof')});
  const sha256 = report.modules['archived-parcel'].sha256;
  report.inputIsolation = await page.evaluate(checkInputIsolation, sha256);
  await page.goto(new URL('/terminal.html', page.url()).href);
  report.terminal = await replayLiveTerminal(page, values.modules, report.modules, parcelScenarios);
  await page.goto(new URL('/isolated', page.url()).href);
  report.liveInput = await page.evaluate(exerciseLiveInput, {
    sha256, liveProbeHash, eof: parcelScenarios.find(s => s.name === 'eof').stdout
  });
} finally {
  server.close();
  await browser.close();
}
if (values.report) {
  await mkdir(dirname(values.report), {recursive: true});
  await writeFile(values.report, JSON.stringify(report, null, 2) + '\n');
}
console.log(values.engine, report.version, Object.keys(report.modules).length,
  'compiled Wasm applications passed, including rendered SVG, restart, output and import checks');
