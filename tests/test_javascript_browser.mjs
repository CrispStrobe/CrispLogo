// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {mkdtemp, readFile, rm, writeFile} from 'node:fs/promises';
import {createServer} from 'node:http';
import {tmpdir} from 'node:os';
import {join, resolve} from 'node:path';
import {parseArgs} from 'node:util';
import {fileURLToPath} from 'node:url';

const {values} = parseArgs({options: {
  compiler: {type: 'string'}, engine: {type: 'string', default: 'chromium'},
  browser: {type: 'string'}, report: {type: 'string'}
}});
if (!values.compiler || !['chromium', 'firefox', 'webkit'].includes(values.engine)) {
  throw Error('Use --compiler PATH [--engine chromium|firefox|webkit] [--browser PATH] [--report PATH]');
}
const compiler = resolve(values.compiler);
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
const work = await mkdtemp(join(tmpdir(), 'Logo JavaScript browser '));
try {
  for (const [name, source] of Object.entries(sources)) {
    await writeFile(join(work, name + '.lgo'), source);
    execFileSync(compiler, ['--target', 'js', name + '.lgo', '-o', name + '.mjs'], {cwd: work});
    const bytes = await readFile(join(work, name + '.mjs'));
    hashes[name] = createHash('sha256').update(bytes).digest('hex');
    assets.set('/' + name + '.mjs', bytes);
  }
  const traceHost = fileURLToPath(new URL('./fixtures/compiler/stars-trace-host.c', import.meta.url));
  for (const name of ['palette', 'setpos']) {
    execFileSync(compiler, ['--target', 'c99', name + '.lgo', '-o', name + '.c'], {cwd: work});
    const binary = join(work, name);
    execFileSync(process.env.CC || 'cc', ['-std=c99', '-DLOGO_NO_MAIN', '-include', name + '.c',
      traceHost, '-lm', '-o', binary], {cwd: work});
    turtleTraces[name] = execFileSync(binary, ['full-trace'], {cwd: work, encoding: 'utf8'})
      .trimEnd().split('\n').map(line => JSON.parse(line));
  }
} finally { await rm(work, {recursive: true, force: true}); }
for (const name of ['js-application', 'js-application-worker']) {
  assets.set('/' + name + '.mjs', await fixture('../compiler/' + name + '.mjs'));
}
assets.set('/page.mjs', await fixture('./javascript_browser_page.mjs'));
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
  const {result, error} = JSON.parse(await page.locator('body').innerText());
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
  assert.deepEqual(result.palette, {status: 0, events: turtleTraces.palette});
  assert.deepEqual(result.setpos, {status: 0, events: turtleTraces.setpos});
  assert.deepEqual(result.setpos.events.filter(event => event.kind === 'line').map(event =>
    [event.x1, event.y1, event.x2, event.y2]),
  [[-12.5, 9.25, 4.5, -6.75], [4.5, -6.75, 8, 2], [7, -2.5, 10.25, 3.5]]);
  assert.deepEqual(result.palette.events.filter(event => event.kind === 'line').map(event =>
    [event.pen_colour, event.bg_colour]),
  [[255, 248], [249, 248], [0, 250], [0, 250], [255, 250], [249, 250]]);
  for (const [name, column, message] of [
    ['int', 9, "InT doesn't like [blue] as input in probe"],
    ['abs', 9, "AbS doesn't like [blue] as input in probe"],
    ['background', 3, "SeTbG doesn't like 255 as input in probe"],
    ['pen', 3, "SeTpC doesn't like 65536 as input in probe"],
    ['setpos', 3, "SeTpOs doesn't like [blue 2] as input in probe"],
    ['setpos-short', 3, "Too few items in [1] in probe"],
    ['setpos-bounds', 3, "Turtle out of bounds in probe"]
  ]) {
    assert.deepEqual(result.languageFailures[name], {status: 1, text: '', events: [],
      diagnostics: [{file: name + '-failure.lgo', line: 2, column, message}]});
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
    paletteEvents: result.palette.events, setposEvents: result.setpos.events,
    languageFailures: result.languageFailures,
    console: expected.text, diagnostic: result.diagnostics[0], turtleEvents: events.length, segments: lines.length,
    stopped: result.stopped, staleDeliveries: 3, sameModuleDrawingReplays: 2,
    sameModulePaletteReplays: 2, sameModuleSetposReplays: 2};
  if (values.report) await writeFile(values.report, JSON.stringify(report, null, 2) + '\n');
  console.log(JSON.stringify(report));
} finally {
  await browser.close();
  server.close();
}
