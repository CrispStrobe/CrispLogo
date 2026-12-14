// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdtemp, readFile, rm, writeFile} from 'node:fs/promises';
import {createServer} from 'node:http';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import {parseArgs} from 'node:util';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {assertTurtleTrace} from './wrap_checks.mjs';
import {assertStartupGeometry, assertStartupTrace} from './startup_checks.mjs';

const {values} = parseArgs({options: {
  compiler: {type: 'string'}, engine: {type: 'string', default: 'chromium'},
  browser: {type: 'string'}, report: {type: 'string'}
}});
if (!values.compiler || !['chromium', 'firefox', 'webkit'].includes(values.engine)) {
  throw Error('Use --compiler PATH [--engine chromium|firefox|webkit] [--browser PATH] [--report PATH]');
}
const compiler = resolve(values.compiler);
const packaged = process.env.LOGOC_WASM_DIR &&
  await import(pathToFileURL(resolve(process.env.LOGOC_WASM_DIR, 'compile-logo.mjs')));
const fixture = relative => readFile(new URL(relative, import.meta.url), 'utf8');
const geometry = JSON.parse(await fixture('./fixtures/compiler/squares-trace.json'));
const archive = fileURLToPath(new URL(
  '../docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip', import.meta.url));
const parcelTranscripts = JSON.parse(await fixture('./fixtures/compiler/parcel-transcripts.json'));
const archived = name => execFileSync('python3', ['-c',
  'import sys, zipfile; sys.stdout.buffer.write(zipfile.ZipFile(sys.argv[1]).read(sys.argv[2]))',
  archive, name]);
const sources = {
  hello: archived('samples/hello'),
  square: archived('samples/square'),
  stars: archived('samples/stars').toString('utf8') + '\n(rerandom 42)\nstars\n',
  'wrap-viewport': await fixture('./fixtures/compiler/wrap-viewport.lgo'),
  'wrap-probe': 'wrap\n  repeat 2 [fd 6]\n',
  parcel: archived('games/parcel'),
  semantics: await fixture('./fixtures/compiler/semantics.lgo'),
  predicates: await fixture('./fixtures/compiler/predicates.lgo'),
  item: await fixture('./fixtures/compiler/item.lgo'),
  'computed-lists': await fixture('./fixtures/compiler/computed-lists.lgo'),
  'item-failure': 'to probe\n  print ItEm 3 [blue gold]\nend\nprobe\n',
  squares: await fixture('../examples/compiler/squares.lgo'),
  fullscreen: await fixture('./fixtures/compiler/stars-fullscreen.lgo'),
  window: await fixture('./fixtures/compiler/stars-window.lgo'),
  palette: await fixture('./fixtures/compiler/stars-palette.lgo'),
  setpos: await fixture('./fixtures/compiler/stars-setpos.lgo'),
  random: await fixture('./fixtures/compiler/stars-random.lgo'),
  'random-host': 'print RaNdOm 10\n(rerandom 42)\nprint random 1000\n',
  'random-failure': 'to probe\n  print RaNdOm 0.5\nend\nprobe\n',
  'rerandom-failure': 'to probe\n  (ReRaNdOm "blue)\nend\nprobe\n',
  'startup-sin': await fixture('./fixtures/compiler/startup-sin.lgo'),
  'startup-remainder': await fixture('./fixtures/compiler/startup-remainder.lgo'),
  'startup-while': await fixture('./fixtures/compiler/startup-while.lgo'),
  'startup-before': await fixture('./fixtures/compiler/startup-before.lgo'),
  'startup-first': await fixture('./fixtures/compiler/startup-first.lgo'),
  'startup-reverse': await fixture('./fixtures/compiler/startup-reverse.lgo'),
  'startup-fput': await fixture('./fixtures/compiler/startup-fput.lgo'),
  'startup-butfirst': await fixture('./fixtures/compiler/startup-butfirst.lgo'),
  'startup-sort': await fixture('./fixtures/compiler/startup-sort.lgo'),
  'startup-drawing': await fixture('./fixtures/compiler/startup-drawing.lgo'),
  'startup-arc-failure': archived('startup').toString('utf8') + '\narcr 12 [bad]\n',
  'startup-drawing-loop': archived('startup').toString('utf8') + '\ncs window\nrepeat 2000000000 [circler 12]\n',
  'butfirst-bytes': 'make "original readword\nmake "held bF :original\nprint readword\nprint :held\nprint :original\n',
  'butfirst-list-failure': 'to probe\n  print BuTfIrSt []\nend\nprobe\n',
  'butfirst-word-failure': 'to probe\n  print bF "\nend\nprobe\n',
  'butfirst-unset-failure': 'to probe\n  local "unset\n  print bF :unset\nend\nprobe\n',
  'fput-bytes': 'repeat 3 [make "value fput readword [] print wordp first :value print listp first :value print :value]\n',
  'fput-failure': 'to probe\n  local "unset\n  print FpUt :unset 42\nend\nprobe\n',
  'fput-element-failure': 'to probe\n  local "unset\n  print FpUt :unset []\nend\nprobe\n',
  'reverse-bytes': 'repeat 3 [make "value reverse readword print wordp :value print listp :value print :value]\n',
  'reverse-failure': 'to probe\n  local "unset\n  print ReVeRsE :unset\nend\nprobe\n',
  'first-list-failure': 'to probe\n  print FiRsT []\nend\nprobe\n',
  'first-word-failure': 'to probe\n  print FiRsT "\nend\nprobe\n',
  'before-failure': 'to probe\n  print BeFoRe? [blue] [gold]\nend\nprobe\n',
  'before-right-failure': 'to probe\n  print BeFoReP "a [gold]\nend\nprobe\n',
  'while-failure': 'to probe\n  WhIlE [1] [print "unreachable]\nend\nprobe\n',
  'while-no-output-failure': 'to empty\n  stop\nend\nto probe\n  WhIlE [empty] []\nend\nprobe\n',
  'while-nested-no-output-failure': 'to empty\n  stop\nend\nto probe\n  WhIlE [not empty] []\nend\nprobe\n',
  'while-input': 'make "condition readword\nwhile [:condition] []\nprint "done\n',
  'while-loop': 'print "while\nwhile [true] []\nprint "unreachable\n',
  'remainder-failure': 'to probe\n  print ReMaInDeR 2 [blue]\nend\nprobe\n',
  'remainder-zero-failure': 'to probe\n  print ReMaInDeR 3 -0.75\nend\nprobe\n',
  'startup-sin-angles': await fixture('./fixtures/compiler/startup-sin-angles.lgo'),
  'sin-failure': 'to probe\n  print SiN [blue]\nend\nprobe\n',
  'startup-int': await fixture('./fixtures/compiler/startup-int.lgo'),
  'int-failure': 'to probe\n  print InT [blue]\nend\nprobe\n',
  'startup-abs': await fixture('./fixtures/compiler/startup-abs.lgo'),
  'abs-failure': 'to probe\n  print AbS [blue]\nend\nprobe\n',
  'background-failure': 'to probe\n  SeTbG 255\nend\nprobe\n',
  'pen-failure': 'to probe\n  SeTpC 65536\nend\nprobe\n',
  'setpos-failure': 'to probe\n  SeTpOs [blue 2]\nend\nprobe\n',
  'setpos-short-failure': 'to probe\n  setpos [1]\nend\nprobe\n',
  'setpos-bounds-failure': 'to probe\n  setpos [1e99 0]\nend\nprobe\n',
  failure: 'print "007\nprint 1 / 0\nprint "after\n',
  occupied: 'print readword\nrepeat 2000000000 [repeat 2000000000 []]\n'
};
const assets = new Map();
const hashes = {};
const turtleTraces = {};
let whileNative, beforeNative, firstNative, reverseNative, reverseBytesNative, fputNative, fputBytesNative;
const tailNative = {};
const work = await mkdtemp(join(tmpdir(), 'Logo JavaScript browser '));
try {
  for (const [name, source] of Object.entries(sources)) {
    await writeFile(join(work, name + '.lgo'), source);
    execFileSync(compiler, ['--target', 'js', name + '.lgo', '-o', name + '.mjs'], {cwd: work});
    let bytes = await readFile(join(work, name + '.mjs'));
    if (packaged && ['stars', 'wrap-viewport', 'wrap-probe', 'startup-before', 'before-failure', 'before-right-failure',
      'startup-first', 'first-list-failure', 'first-word-failure', 'startup-reverse',
      'reverse-bytes', 'reverse-failure', 'startup-fput', 'fput-bytes', 'fput-failure', 'fput-element-failure',
      'startup-butfirst', 'startup-sort', 'butfirst-bytes', 'butfirst-list-failure',
      'butfirst-word-failure', 'butfirst-unset-failure', 'startup-drawing', 'startup-arc-failure',
      'startup-drawing-loop'].includes(name)) {
      const generated = await packaged.compileLogo(source, {profile: 'js', filename: name + '.lgo'});
      assert.equal(generated, bytes.toString('utf8'));
      bytes = Buffer.from(generated);
    }
    hashes[name] = createHash('sha256').update(bytes).digest('hex');
    assets.set('/' + name + '.mjs', bytes);
  }
  const traceHost = fileURLToPath(new URL('./fixtures/compiler/stars-trace-host.c', import.meta.url));
  for (const name of ['palette', 'setpos', 'startup-sin-angles', 'wrap-viewport', 'stars', 'startup-drawing']) {
    execFileSync(compiler, ['--target', 'c99', name + '.lgo', '-o', name + '.c'], {cwd: work});
    const binary = join(work, name);
    execFileSync(process.env.CC || 'cc', ['-std=c99', '-DLOGO_NO_MAIN', '-include', name + '.c',
      traceHost, '-lm', '-o', binary], {cwd: work});
    const args = name === 'wrap-viewport' ? ['full-trace', '320', '320'] : ['full-trace'];
    turtleTraces[name] = execFileSync(binary, args, {cwd: work, encoding: 'utf8'})
      .trimEnd().split('\n').map(line => JSON.parse(line));
  }
  execFileSync(compiler, ['--target', 'c99', 'startup-while.lgo', '-o', 'startup-while.c'], {cwd: work});
  const whileBinary = join(work, 'startup-while');
  execFileSync(process.env.CC || 'cc', ['-std=c99', 'startup-while.c', '-lm', '-o', whileBinary], {cwd: work});
  whileNative = execFileSync(whileBinary, {encoding: 'utf8'});
  assert.equal(whileNative, await fixture('./fixtures/compiler/startup-while.stdout'));
  execFileSync(compiler, ['--target', 'c99', 'startup-before.lgo', '-o', 'startup-before.c'], {cwd: work});
  const beforeBinary = join(work, 'startup-before');
  execFileSync(process.env.CC || 'cc', ['-std=c99', 'startup-before.c', '-lm', '-o', beforeBinary], {cwd: work});
  beforeNative = execFileSync(beforeBinary, {encoding: 'utf8'});
  assert.equal(beforeNative, await fixture('./fixtures/compiler/startup-before.stdout'));
  execFileSync(compiler, ['--target', 'c99', 'startup-first.lgo', '-o', 'startup-first.c'], {cwd: work});
  const firstBinary = join(work, 'startup-first');
  execFileSync(process.env.CC || 'cc', ['-std=c99', 'startup-first.c', '-lm', '-o', firstBinary], {cwd: work});
  firstNative = execFileSync(firstBinary, {encoding: 'utf8'});
  assert.equal(firstNative, await fixture('./fixtures/compiler/startup-first.stdout'));
  execFileSync(compiler, ['--target', 'c99', 'startup-reverse.lgo', '-o', 'startup-reverse.c'], {cwd: work});
  const reverseBinary = join(work, 'startup-reverse');
  execFileSync(process.env.CC || 'cc', ['-std=c99', 'startup-reverse.c', '-lm', '-o', reverseBinary], {cwd: work});
  reverseNative = execFileSync(reverseBinary, {encoding: 'utf8'});
  assert.equal(reverseNative, await fixture('./fixtures/compiler/startup-reverse.stdout'));
  execFileSync(compiler, ['--target', 'c99', 'startup-fput.lgo', '-o', 'startup-fput.c'], {cwd: work});
  const fputBinary = join(work, 'startup-fput');
  execFileSync(process.env.CC || 'cc', ['-std=c99', 'startup-fput.c', '-lm', '-o', fputBinary], {cwd: work});
  fputNative = execFileSync(fputBinary, {encoding: 'utf8'});
  assert.equal(fputNative, await fixture('./fixtures/compiler/startup-fput.stdout'));
  for (const name of ['startup-butfirst', 'startup-sort', 'butfirst-bytes']) {
    execFileSync(compiler, ['--target', 'c99', name + '.lgo', '-o', name + '.c'], {cwd: work});
    const binary = join(work, name);
    execFileSync(process.env.CC || 'cc', ['-std=c99', name + '.c', '-lm', '-o', binary], {cwd: work});
    const input = name === 'butfirst-bytes' ? Buffer.from([0x80, 120, 0xff, 10, ...Buffer.from('later\n')]) : Buffer.alloc(0);
    tailNative[name] = execFileSync(binary, {input}).toString('latin1');
    assert.equal(tailNative[name], name === 'butfirst-bytes' ? 'later\nx\xff\n\x80x\xff\n' :
      await fixture('./fixtures/compiler/' + name + '.stdout'));
  }
  execFileSync(compiler, ['--target', 'c99', 'fput-bytes.lgo', '-o', 'fput-bytes.c'], {cwd: work});
  const fputBytesBinary = join(work, 'fput-bytes');
  execFileSync(process.env.CC || 'cc', ['-std=c99', 'fput-bytes.c', '-lm', '-o', fputBytesBinary], {cwd: work});
  fputBytesNative = execFileSync(fputBytesBinary, {input: Buffer.from([0x81, 0xff, 1, 65, 13, 10, 10])}).toString('latin1');
  assert.equal(fputBytesNative, 'true\nfalse\n\x81\xff\x01A\ntrue\nfalse\n\nfalse\ntrue\n[]\n');
  execFileSync(compiler, ['--target', 'c99', 'reverse-bytes.lgo', '-o', 'reverse-bytes.c'], {cwd: work});
  const reverseBytesBinary = join(work, 'reverse-bytes');
  execFileSync(process.env.CC || 'cc', ['-std=c99', 'reverse-bytes.c', '-lm', '-o', reverseBytesBinary], {cwd: work});
  reverseBytesNative = execFileSync(reverseBytesBinary, {input: Buffer.from([0x81, 0xff, 1, 65, 13, 10, 10])}).toString('latin1');
  assert.equal(reverseBytesNative, 'true\nfalse\nA\x01\xff\x81\ntrue\nfalse\n\nfalse\ntrue\n\n');
} finally { await rm(work, {recursive: true, force: true}); }
for (const name of ['js-application', 'js-application-worker']) {
  assets.set('/' + name + '.mjs', await fixture('../compiler/' + name + '.mjs'));
}
assets.set('/page.mjs', await fixture('./javascript_browser_page.mjs'));
assets.set('/fixed-entropy-worker.mjs', `
import './js-application-worker.mjs';
crypto.getRandomValues = words => {
  if (!(words instanceof Uint32Array) || words.length !== 1) throw Error('Expected one uint32 entropy word');
  words[0] = 0x89abcdef;
  self.postMessage({type: 'entropy'});
  return words;
};
`);
const parcelInputs = Object.fromEntries(parcelTranscripts.map(({name, stdin}) => [name, stdin]));
assets.set('/parcel-inputs.mjs', 'export default ' + JSON.stringify(parcelInputs));
assets.set('/', '<!doctype html><meta charset="utf-8"><body><script>globalThis.inlineScriptRan=true</script>' +
  '<script type="module" src="/page.mjs"></script></body>');
const csp = "default-src 'none'; script-src 'self'; worker-src 'self'; connect-src 'none'";
const server = createServer((request, response) => {
  response.writeHead(assets.has(request.url) ? 200 : 404, {
    'Content-Security-Policy': csp,
    'Content-Type': request.url === '/' ? 'text/html' : 'text/javascript'
  });
  response.end(assets.get(request.url));
});
const playwright = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');
const browser = await playwright[values.engine].launch({executablePath: values.browser, headless: true});
try {
  await new Promise((resolve, reject) => { server.once('error', reject); server.listen(0, '127.0.0.1', resolve); });
  const origin = 'http://127.0.0.1:' + server.address().port;
  const context = await browser.newContext({serviceWorkers: 'block', bypassCSP: false});
  const requests = new Set();
  context.on('request', request => requests.add(request.url()));
  const page = await context.newPage();
  await page.goto(origin);
  await page.locator('body[data-finished="yes"]').waitFor({timeout: 20000});
  // Keep the exact diagnostic text; rendered innerText collapses whitespace.
  const {result, error} = JSON.parse(await page.locator('body').textContent());
  assert.ok(!error, error);
  const expected = {status: 0, text: '5\n90\n0\n-1\n120\n9\n3\ndone\n'};
  assert.deepEqual(result.consoleResult, expected);
  assert.deepEqual(result.predicates, {status: 0,
    text: '3\ntrue\n9\nfalse\ntrue\nfalse\ntrue\nfalse\ntrue\nfalse\ntrue\nfalse\n3\n4\ntrue\nfalse\ntrue\nfalse\n'});
  assert.deepEqual(result.item, {status: 0,
    text: '2\n003\nblue [gold]\n\nO\n2\n6\ngold\ntrue\ntrue\nfalse\ntrue\n6\n'});
  assert.deepEqual(result.computedLists, {status: 0, text: await fixture('./fixtures/compiler/computed-lists.stdout')});
  assert.deepEqual(result.startupInt, {status: 0, text: await fixture('./fixtures/compiler/startup-int.stdout')});
  assert.deepEqual(result.startupAbs, {status: 0, text: await fixture('./fixtures/compiler/startup-abs.stdout')});
  assert.deepEqual(result.startupSin, {status: 0, text: await fixture('./fixtures/compiler/startup-sin.stdout')});
  assert.deepEqual(result.startupRemainder, {status: 0, text: await fixture('./fixtures/compiler/startup-remainder.stdout')});
  assert.deepEqual(result.startupWhile, {status: 0, text: whileNative});
  assert.deepEqual(result.startupBefore, {status: 0, text: beforeNative});
  assert.deepEqual(result.startupFirst, {status: 0, text: firstNative});
  assert.deepEqual(result.startupReverse, {status: 0, text: reverseNative});
  assert.deepEqual(result.startupFput, {status: 0, text: fputNative});
  assert.deepEqual(result.startupButfirst, {status: 0, text: tailNative['startup-butfirst']});
  assert.deepEqual(result.startupSort, {status: 0, text: tailNative['startup-sort']});
  for (const name of ['startup-butfirst', 'startup-sort', 'butfirst-bytes']) {
    assert.deepEqual(result.tailReplays[name], Array.from({length: 2}, () =>
      ({status: 0, text: tailNative[name], diagnostics: []})));
  }
  assert.deepEqual(result.butfirstByteWorker, {status: 0, text: tailNative['butfirst-bytes']});
  assert.deepEqual(result.fputReplays, Array.from({length: 2}, () =>
    ({status: 0, text: fputNative, diagnostics: []})));
  assert.deepEqual(result.fputByteWorker, {status: 0, text: fputBytesNative});
  assert.deepEqual(result.fputByteReplays, Array.from({length: 2}, () =>
    ({status: 0, text: fputBytesNative, diagnostics: []})));
  assert.deepEqual(result.reverseReplays, Array.from({length: 2}, () =>
    ({status: 0, text: reverseNative, diagnostics: []})));
  assert.deepEqual(result.reverseByteWorker, {status: 0, text: reverseBytesNative});
  assert.deepEqual(result.reverseByteReplays, Array.from({length: 2}, () =>
    ({status: 0, text: reverseBytesNative, diagnostics: []})));
  assert.deepEqual(result.firstReplays, Array.from({length: 2}, () =>
    ({status: 0, text: firstNative, diagnostics: []})));
  assert.deepEqual(result.beforeReplays, Array.from({length: 2}, () =>
    ({status: 0, text: beforeNative, diagnostics: []})));
  assert.deepEqual(result.whileReplays, Array.from({length: 2}, () =>
    ({status: 0, text: whileNative, diagnostics: []})));
  const whileCancelled = {status: 2, text: '', diagnostics: [
    {file: 'while-input.lgo', line: 2, column: 1, message: 'Stopped!'}
  ]};
  const whileFailed = {status: 1, text: '', diagnostics: [
    {file: 'while-input.lgo', line: 2, column: 1, message: 'while is not true or false'}
  ]};
  const whileFresh = {status: 0, text: 'done\n', diagnostics: []};
  assert.deepEqual(result.whileLifecycle, [whileCancelled, whileFailed, whileFresh,
    whileCancelled, whileFailed, whileFresh]);
  assert.deepEqual(result.whileStopped, {status: 'AbortError', text: 'while\n', freshWorker: true,
    restarted: {status: 0, text: whileNative}});
  assert.equal(result.startupSinAngles.status, 0);
  const sinNative = turtleTraces['startup-sin-angles'];
  assert.equal(sinNative.length, 453);
  assert.equal(result.startupSinAngles.events.length, sinNative.length);
  const sinTolerance = 2 ** -24;
  let sinMaximumDelta = 0;
  for (let i = 0; i < sinNative.length; i++) {
    const actual = result.startupSinAngles.events[i], expected = sinNative[i];
    assert.deepEqual(Object.keys(actual).sort(), Object.keys(expected).sort());
    for (const [field, value] of Object.entries(expected)) {
      if (['x1', 'y1', 'x2', 'y2', 'heading'].includes(field)) {
        const delta = Math.abs(actual[field] - Math.fround(value));
        assert.ok(delta <= sinTolerance, `SIN event ${i} ${field}: ${delta} > ${sinTolerance}`);
        sinMaximumDelta = Math.max(sinMaximumDelta, delta);
      } else assert.equal(actual[field], value);
    }
  }
  const randomExpected = await fixture('./fixtures/compiler/stars-random.stdout');
  assert.deepEqual(result.random, {status: 0, text: randomExpected});
  assert.deepEqual(result.randomReplays, Array.from({length: 2}, () =>
    ({status: 0, text: randomExpected, draws: 0, diagnostics: []})));
  assert.deepEqual(result.randomHost, [0x89abcdef, 0x12345678, 0xffffffff].map(word =>
    ({status: 0, text: (word % 10) + '\n' + (0xc2f57bd6 % 1000) + '\n', draws: 1, diagnostics: []})));
  assert.deepEqual(result.randomHostFailures, ['unavailable', 'rejected draw', 'rejected draw'].map((reason, i) =>
    ({status: 1, text: '', draws: i === 0 ? 0 : 1, diagnostics: [
      {file: 'random-host.lgo', line: 1, column: 7, message: 'Random host ' + reason}
    ]})));
  assert.deepEqual(result.randomWorker, result.randomHost[0]);
  assert.deepEqual(result.palette, {status: 0, events: turtleTraces.palette});
  const drawings = {};
  for (const name of ['wrap-viewport', 'stars', 'startup-drawing']) {
    const {status, events} = result.drawings[name];
    assert.equal(status, 0);
    const startup = name === 'startup-drawing';
    const maximumDelta = (startup ? assertStartupTrace : assertTurtleTrace)(events, turtleTraces[name]);
    if (startup) assertStartupGeometry(turtleTraces[name]);
    drawings[name] = {events: events.length, strokes: events.filter(e => e.kind === 'line').length,
      penUpMoves: events.filter(e => e.kind === 'pose' && !e.pen_down).length,
      maximumDelta, tolerance: startup ? 0.0002 : 0.0001,
      ...(startup ? {geometryDelta: assertStartupGeometry(events), headingTolerance: 0.001} : {}),
      nativeTraceSHA256: createHash('sha256').update(JSON.stringify(turtleTraces[name])).digest('hex')};
  }
  assert.equal(drawings.stars.strokes, 250);
  assert.equal(drawings.stars.penUpMoves, 50);
  assert.deepEqual(result.startupLifecycle, {
    cancel: {status: 2, text: '', strokes: 3, diagnostics: [{
      file: 'startup-drawing.lgo', line: 9, column: 3, message: 'Stopped!',
    }]},
    reject: {status: 1, text: '', strokes: 1, diagnostics: [{
      file: 'startup-drawing.lgo', line: 9, column: 35, message: 'Turtle host rejected event in arc.walk',
    }]},
    fresh: {status: 0, text: '', strokes: 145, diagnostics: []},
  });
  assert.deepEqual(result.startupStopped, {status: 'AbortError', strokes: 1, freshWorker: true,
    restarted: {status: 0, events: drawings['startup-drawing'].events}});
  const badViewport = {status: 1, events: ['wrap'], diagnostics: [
    {file: 'wrap-probe.lgo', line: 2, column: 13, message: 'WRAP movement requires a turtle viewport'}
  ]};
  assert.deepEqual(result.wrapLifecycle, {
    workerInvalid: badViewport, missing: badViewport, invalid: badViewport,
    rejected: {status: 1, events: ['wrap', 'line'], diagnostics: [
      {file: 'wrap-probe.lgo', line: 2, column: 13, message: 'Turtle host rejected event'}
    ]},
    cancelled: {status: 2, events: ['wrap'], diagnostics: [
      {file: 'wrap-probe.lgo', line: 2, column: 3, message: 'Stopped!'}
    ]},
    fresh: {status: 0, events: ['wrap', 'line', 'pose', 'line', 'pose'], diagnostics: []}
  });
  assert.deepEqual(result.setpos, {status: 0, events: turtleTraces.setpos});
  assert.deepEqual(result.setpos.events.filter(event => event.kind === 'line').map(event =>
    [event.x1, event.y1, event.x2, event.y2]),
  [[-12.5, 9.25, 4.5, -6.75], [4.5, -6.75, 8, 2], [7, -2.5, 10.25, 3.5]]);
  assert.deepEqual(result.palette.events.filter(event => event.kind === 'line').map(event =>
    [event.pen_colour, event.bg_colour]),
  [[255, 248], [249, 248], [0, 250], [0, 250], [255, 250], [249, 250]]);
  for (const [name, column, message, line = 2] of [
    ['startup-arc', 31, "abs doesn't like [bad] as input in arc.walk", 6],
    ['int', 9, "InT doesn't like [blue] as input in probe"],
    ['abs', 9, "AbS doesn't like [blue] as input in probe"],
    ['sin', 9, "SiN doesn't like [blue] as input in probe"],
    ['remainder', 9, "ReMaInDeR doesn't like [blue] as input in probe"],
    ['remainder-zero', 9, "Can't divide by zero in probe"],
    ['before', 9, "BeFoRe? doesn't like [blue] as input in probe"],
    ['before-right', 9, "BeFoReP doesn't like [gold] as input in probe"],
    ['first-list', 9, 'Too few items in [] in probe'],
    ['first-word', 9, 'Too few items in  in probe'],
    ['reverse', 9, "ReVeRsE doesn't like  as input in probe", 3],
    ['fput', 9, "FpUt doesn't like 42 as input in probe", 3],
    ['fput-element', 9, "FpUt doesn't like  as input in probe", 3],
    ['butfirst-list', 9, "BuTfIrSt doesn't like [] as input in probe"],
    ['butfirst-word', 9, "bF doesn't like  as input in probe"],
    ['butfirst-unset', 9, "bF doesn't like  as input in probe", 3],
    ['while', 3, 'while is not true or false in probe'],
    ['while-no-output', 3, 'while is not true or false in probe', 5],
    ['while-nested-no-output', 14, "empty didn't output in probe", 5],
    ['random', 9, "RaNdOm doesn't like 0.5 as input in probe"],
    ['rerandom', 4, "ReRaNdOm doesn't like blue as input in probe"],
    ['background', 3, "SeTbG doesn't like 255 as input in probe"],
    ['pen', 3, "SeTpC doesn't like 65536 as input in probe"],
    ['setpos', 3, "SeTpOs doesn't like [blue 2] as input in probe"],
    ['setpos-short', 3, "Too few items in [1] in probe"],
    ['setpos-bounds', 3, "Turtle out of bounds in probe"]
  ]) {
    assert.deepEqual(result.languageFailures[name], {status: 1, text: '', events: [],
      diagnostics: [{file: name + '-failure.lgo', line, column, message}]});
  }
  assert.equal(result.itemFailure, 1);
  assert.deepEqual(result.itemDiagnostics, [
    {file: 'item-failure.lgo', line: 2, column: 9, message: 'Too few items in [] in probe'}
  ]);
  for (const {name, stdout} of parcelTranscripts) {
    assert.deepEqual(result.parcel[name], {status: 0, text: stdout}, 'Parcel ' + name);
  }
  assert.equal(result.badInput, 'TypeError');
  assert.equal(result.stopped, 'AbortError');
  assert.equal(result.marker, 'occupied\n');
  assert.equal(result.failure, 1);
  assert.equal(result.prefix, '007\n');
  assert.deepEqual(result.diagnostics, [{file: 'failure.lgo', line: 2, column: 9, message: "Can't divide by zero"}]);

  assert.deepEqual(result.hello, {status: 0, text: 'Hello from Pico Logo\n'});
  assert.equal(result.square.status, 0);
  assert.equal(result.square.text, 'Square complete\n');
  const square = result.square.events;
  assert.equal(square[0].kind, 'clear');
  const archivedLines = square.filter(event => event.kind === 'line');
  const archivedEdges = [[0, 0, 0, 80], [0, 80, 80, 80], [80, 80, 80, 0], [80, 0, 0, 0]];
  assert.equal(archivedLines.length, archivedEdges.length);
  archivedLines.forEach((event, i) => coordinates([event.x1, event.y1, event.x2, event.y2], archivedEdges[i]));
  coordinates([square.at(-1).x2, square.at(-1).y2, square.at(-1).heading], [0, 0, 360]);
  assert.equal(square.at(-1).visible, false);
  assert.equal(result.drawing, 0);
  const {events} = result;
  const kinds = events.map(event => ({line: 'L', pose: 'P'})[event.kind] || '?').join('');
  assert.equal(kinds, 'LPP'.repeat(4) + 'PPP' + 'LPP' + 'PP' + 'LPP'.repeat(2));
  const lines = events.filter(event => event.kind === 'line');
  function coordinates(actual, expected) {
    expected.forEach((value, i) => assert.ok(Math.abs(actual[i] - value) < 0.0001,
      'Expected ' + actual + ' to match ' + expected));
  }
  lines.forEach((event, i) => coordinates([event.x1, event.y1, event.x2, event.y2], geometry.segments[i]));
  const pose = events.at(-1);
  coordinates([pose.x2, pose.y2, pose.heading], geometry.pose);
  assert.equal(pose.pen_down, geometry.pen_down);
  assert.equal(pose.visible, true);
  assert.ok([...requests].every(url => new URL(url).origin === origin), 'Unexpected external request');
  const report = {engine: values.engine, version: browser.version(), policy: csp, moduleSHA256: hashes,
    archivedExamples: {hello: result.hello.text, square: result.square.text, squareSegments: archivedLines.length,
      parcel: Object.keys(result.parcel)},
    predicates: result.predicates.text, item: result.item.text, itemDiagnostic: result.itemDiagnostics[0],
    computedLists: result.computedLists.text, startupInt: result.startupInt.text, startupAbs: result.startupAbs.text,
    startupSin: result.startupSin.text, startupRemainder: result.startupRemainder.text,
    startupWhile: result.startupWhile.text, whileLifecycle: result.whileLifecycle, whileStopped: result.whileStopped,
    startupReverse: result.startupReverse.text, reverseCompiler: packaged ? 'wasm' : 'native',
    reverseNativeSHA256: createHash('sha256').update(reverseNative).digest('hex'), sameModuleReverseReplays: 2,
    reverseByteWorker: result.reverseByteWorker, reverseByteReplays: result.reverseByteReplays,
    startupFput: result.startupFput.text, fputCompiler: packaged ? 'wasm' : 'native',
    fputNativeSHA256: createHash('sha256').update(fputNative).digest('hex'), sameModuleFputReplays: 2,
    fputByteWorker: result.fputByteWorker, fputByteReplays: result.fputByteReplays,
    startupButfirst: result.startupButfirst.text, startupSort: result.startupSort.text,
    startupLifecycle: result.startupLifecycle, startupStopped: result.startupStopped,
    startupDrawingCompiler: packaged ? 'wasm' : 'native', sameModuleStartupDrawingReplays: 2,
    retiredStartupDeliveries: 4,
    butfirstCompiler: packaged ? 'wasm' : 'native', tailReplays: result.tailReplays,
    butfirstByteWorker: result.butfirstByteWorker,
    startupFirst: result.startupFirst.text, firstCompiler: packaged ? 'wasm' : 'native',
    firstNativeSHA256: createHash('sha256').update(firstNative).digest('hex'), sameModuleFirstReplays: 2,
    whileNativeSHA256: createHash('sha256').update(whileNative).digest('hex'),
    sine: {angles: 226, events: sinNative.length,
      maximumDelta: sinMaximumDelta, tolerance: sinTolerance,
      nativeTraceSHA256: createHash('sha256').update(JSON.stringify(sinNative)).digest('hex')},
    random: result.random.text, randomHost: result.randomHost, randomWorker: result.randomWorker,
    randomHostFailures: result.randomHostFailures,
    drawings, wrapLifecycle: result.wrapLifecycle, wrapCompiler: packaged ? 'wasm' : 'native',
    sameModuleWrapReplays: 2, sameModuleStarsReplays: 2,
    paletteEvents: result.palette.events, setposEvents: result.setpos.events,
    languageFailures: result.languageFailures,
    console: expected.text, diagnostic: result.diagnostics[0], turtleEvents: events.length, segments: lines.length,
    stopped: result.stopped, staleDeliveries: 3, sameModuleDrawingReplays: 2,
    sameModulePaletteReplays: 2, sameModuleSetposReplays: 2, sameModuleRandomReplays: 2,
    sameModuleWhileReplays: 2, retiredWhileDeliveries: 3};
  if (values.report) await writeFile(values.report, JSON.stringify(report, null, 2) + '\n');
  console.log(JSON.stringify(report));
} finally {
  await browser.close();
  server.close();
}
