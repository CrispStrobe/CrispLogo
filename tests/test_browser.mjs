// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
// Real browser + real Worker + compiled WASM acceptance. No production test hooks.
import assert from 'node:assert/strict';
import {createServer} from 'node:http';
import {readFile, realpath, mkdir, writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {basename, dirname, extname, resolve, sep} from 'node:path';
import {fileURLToPath} from 'node:url';

const options = {root: fileURLToPath(new URL('../web/', import.meta.url)), report: 'browser-report.json'};
for (let i = 2; i < process.argv.length; i += 2) {
  const key = process.argv[i].slice(2);
  if (!['root', 'browser', 'report', 'screenshot'].includes(key) || !process.argv[i + 1]) throw new Error('Usage: --root DIR --browser EXECUTABLE --report JSON --screenshot PNG');
  options[key] = process.argv[i + 1];
}
const root = await realpath(resolve(options.root));
const requests = [], external = [], blocked = new Set();
const mime = {'.html': 'text/html', '.mjs': 'application/javascript', '.js': 'application/javascript', '.wasm': 'application/wasm', '.json': 'application/json', '.css': 'text/css'};
const server = createServer(async (request, response) => {
  let pathname, status = 200, bytes;
  try {
    pathname = decodeURIComponent(new URL(request.url, 'http://localhost').pathname);
    if (pathname.includes('\\') || pathname.includes('\0') || pathname.split('/').includes('..')) throw new Error('Invalid path');
    if (blocked.has(pathname)) { status = 404; throw new Error('Missing fixture'); }
    const path = await realpath(resolve(root, '.' + (pathname === '/' ? '/index.html' : pathname)));
    if (!path.startsWith(root + sep)) { status = 403; throw new Error('Outside package'); }
    bytes = await readFile(path);
    response.setHeader('Content-Type', mime[extname(path)] || 'application/octet-stream');
  } catch { status = status === 200 ? 404 : status; bytes = Buffer.from('Unavailable'); }
  requests.push({path: pathname || request.url, status, bytes: bytes.length});
  response.writeHead(status, {'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff'});
  response.end(bytes);
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const origin = 'http://127.0.0.1:' + server.address().port;
const report = {schema: 'pico-logo-browser-qualification-v1', started: new Date().toISOString(), node: process.version,
  runtime: 'real browser, real Web Workers, compiled local WASM', expectedScenarios: 13, screenshot: null, inputs: {}, scenarios: [], requests, externalRequests: external};
for (const path of ['index.html', 'harness.mjs', 'session.mjs', 'worker.mjs', 'protocol.mjs', 'turtle.mjs', 'runtime/build.json', 'runtime/pico-logo.mjs', 'runtime/pico-logo.wasm']) {
  const bytes = await readFile(resolve(root, path));
  report.inputs[path] = {size: bytes.length, sha256: createHash('sha256').update(bytes).digest('hex')};
}

// This function is serialized into the browser unchanged by Playwright.
async function exercise({mode, limits = {}}) {
  const {LogoBrowserSession} = await import(new URL('./session.mjs', location.href));
  const events = [], workers = [], observations = [];
  const check = (condition, message) => { if (!condition) throw new Error(message); };
  const text = kind => events.filter(event => event.kind === kind).map(event => event.text).join('');
  const until = async predicate => {
    const deadline = performance.now() + 12000;
    while (!predicate()) { check(performance.now() < deadline, 'Timed out awaiting a native worker message'); await new Promise(resolve => setTimeout(resolve, 5)); }
  };
  const session = new LogoBrowserSession({limits: {timeoutMs: 12000, initTimeoutMs: 12000, ...limits},
    workerFactory(url, options) {
      const worker = new Worker(url, options);
      const record = {worker, messages: [], callbacks: [], terminations: 0};
      workers.push(record);
      const add = worker.addEventListener.bind(worker), remove = worker.removeEventListener.bind(worker), terminate = worker.terminate.bind(worker);
      add('message', event => record.messages.push(structuredClone(event.data)));
      worker.addEventListener = (type, callback, ...args) => { if (type === 'message') record.callbacks.push(callback); return add(type, callback, ...args); };
      worker.removeEventListener = (type, callback, ...args) => remove(type, callback, ...args);
      worker.terminate = () => { record.terminations++; terminate(); };
      return worker;
    }, onEvent(event) { events.push(event); }});
  async function run(source, input = '') {
    events.length = 0;
    const result = await session.run(source, {input});
    const observed = {source, result, stdout: text('stdout'), stderr: text('stderr'), events: structuredClone(events)};
    observations.push(observed);
    return observed;
  }
  try {
    if (mode === 'execution') {
      const arithmetic = await run('print sum 20 22\n');
      check(arithmetic.result.status === 'ok' && arithmetic.stdout === '42\n', 'arithmetic must execute in WASM');
      const recursive = await run('to fact :n\nif equal? :n 0 [output 1]\noutput product :n fact difference :n 1\nend\nprint fact 6\n');
      check(recursive.result.status === 'ok' && recursive.stdout === '720\n', 'recursive procedure must execute');
      const defined = await run('make "secret 7\n');
      const fresh = await run('print name? "secret\n');
      check(defined.result.nativeRunId === '0:3' && fresh.result.nativeRunId === '0:4', 'same worker native IDs must increase');
      check(fresh.stdout === 'false\n' && workers.length === 1, 'fresh workspace must reuse the initialized worker');
      const negated = await run('to two.p\noutput 2\nend\nto sample\nprint -two.p\nprint 10 + -(two.p)\nend\nsample\n');
      check(negated.result.status === 'ok' && negated.stdout === '-2\n8\n' && negated.stderr === '',
        'negated procedure results in the worker: ' + JSON.stringify([negated.stdout, negated.stderr]));
    } else if (mode === 'errors') {
      for (const source of ['notaprocedure\nprint 7\n', 'print quotient 1 0\nprint 7\n', 'repeat 4 [forward 1\n', 'to unfinished :x\nprint :x\n']) {
        const error = await run(source);
        check(error.result.status === 'error' && error.stdout === '' && error.stderr.length > 0, 'source error must be explicit and fail fast');
      }
      const missingName = await run('print 7\nto\nend\npo "end\n');
      check(missingName.result.status === 'error' && missingName.stdout === '7\n' &&
        missingName.stderr.includes(':2: Not enough inputs to to'), 'bare TO must fail on its title line');
      const exponents = await run('print 1n2147483648\nmake "x item 1 [1n2147483648]\nprint :x\nprint sum :x 0\nprint 100n2\n');
      check(exponents.result.status === 'ok' && exponents.stdout === '0\n1n2147483648\n0\n1\n' &&
        exponents.stderr === '', 'literal and stored-word N exponents must agree and preserve the word spelling');
      const index = await run('print "before\nprint ItEm "2147483648 [a b]\nprint "after\n');
      check(index.result.status === 'error' && index.stdout === 'before\n' &&
        index.stderr === "<browser>:2: ItEm doesn't like 2147483648 as input\n", 'invalid ITEM must stop at its source line');
      check((await run('print 9\n')).stdout === '9\n', 'successful recovery after errors');
    } else if (mode === 'input-storage') {
      const options = {input: 'original\n'};
      const pending = session.run('print readword\n', options);
      options.input = 'changed\n';
      const result = await pending;
      observations.push({result, stdout: text('stdout')});
      check(result.status === 'ok' && text('stdout') === 'original\n', 'run must capture supplied input');
      const maxWord = 'x'.repeat(255);
      const maximum = await run('print readword\n', maxWord);
      check(maximum.result.status === 'ok' && maximum.stdout === maxWord + '\n', 'READWORD must retain all 255 bytes');
      const oversized = await run('print "before\nprint readword\nprint "after\n', maxWord + 'x\n');
      check(oversized.result.status === 'error' && oversized.stdout === 'before\n' &&
        oversized.stderr === '<browser>:2: READWORD input exceeds 255 bytes\n', 'oversized READWORD must fail on its source line');
      check((await run('print readword\n', 'new\n')).stdout === 'new\n', 'input must reset');
      check((await run('open "record\n')).result.status === 'error', 'storage must be absent');
      check((await run('print file? "record\n')).stdout === 'false\n', 'storage must remain absent in next run');
    } else if (mode === 'drawing') {
      const {TurtleCanvas} = await import(new URL('./turtle.mjs', location.href));
      const canvas = document.getElementById('canvas'), overlay = document.getElementById('turtle');
      const drawing = new TurtleCanvas(canvas, overlay);
      const square = await run('clearscreen\nhideturtle\nrepeat 4 [forward 80 right 90]\n');
      check(square.result.status === 'ok', 'square execution');
      const lines = square.events.filter(event => event.kind === 'turtle' && event.event.type === 'line').map(event => event.event);
      const expected = [[0, 0, 0, 80], [0, 80, 80, 80], [80, 80, 80, 0], [80, 0, 0, 0]];
      check(lines.length === 4, 'four original square edges');
      lines.forEach((line, i) => ['x1', 'y1', 'x2', 'y2'].forEach((key, j) => check(Math.abs(line[key] - expected[i][j]) < 0.0001, 'independent square coordinate ' + i + '/' + key)));
      for (const event of square.events) if (event.kind === 'turtle') drawing.apply(event.event);
      const alpha = (x, y) => canvas.getContext('2d').getImageData(x, y, 1, 1).data[3];
      const edgePixels = [[320, 200], [360, 160], [400, 200], [360, 240]].map(([x, y]) => alpha(x, y));
      check(edgePixels.every(value => value > 0) && alpha(360, 200) === 0, 'canvas must render edges with an empty interior');
      observations.push({edgePixels, interiorAlpha: alpha(360, 200)});
      const gap = await run('clearscreen hideturtle forward 20 penup forward 10 pendown forward 20\n');
      const segments = gap.events.filter(event => event.kind === 'turtle' && event.event.type === 'line').map(event => event.event);
      check(segments.length === 2 && segments[0].y1 === 0 && segments[0].y2 === 20 && segments[1].y1 === 30 && segments[1].y2 === 50, 'pen-up gap coordinates');
      for (const event of gap.events) if (event.kind === 'turtle') drawing.apply(event.event);
      check(alpha(320, 230) > 0 && alpha(320, 215) === 0 && alpha(320, 200) > 0, 'canvas must preserve the pen-up gap');
    } else if (mode === 'stop-stale') {
      const pending = session.run('catch "error [forever []]\n');
      await until(() => workers[0]?.messages.some(message => message.type === 'begin'));
      const retired = workers[0], started = performance.now();
      check(session.stop(), 'Stop must own an active native run');
      check(retired.terminations === 1, 'Stop must terminate synchronously');
      const replacement = session.run('forever []\n'); // before awaiting cancellation
      check((await pending).reason === 'stopped', 'caught infinite loop must be cancelled');
      await until(() => workers[1]?.messages.some(message => message.type === 'begin'));
      const realBegin = workers[1].messages.find(message => message.type === 'begin');
      const stale = {...realBegin, type: 'events', sequence: 1, events: [{kind: 'stdout', text: 'STALE', bytes: 5}]};
      const rejected = session.diagnostics.rejectedMessages;
      retired.callbacks[0]({data: {...stale, generation: retired.messages.find(message => message.type === 'begin').generation}});
      retired.callbacks[0]({data: stale}); // forged current IDs still belong to retired Worker
      check(session.diagnostics.rejectedMessages === rejected + 2 && text('stdout') === '', 'retired deliveries must be refused');
      check(session.stop(), 'replacement loop remains active');
      check((await replacement).reason === 'stopped', 'second Stop must work');
      const restart = await run('print 7\n');
      check(restart.result.status === 'ok' && restart.stdout === '7\n', 'restart must succeed immediately');
      observations.push({stopAndRestartMs: performance.now() - started, rejectedMessages: session.diagnostics.rejectedMessages});
    } else if (mode === 'dispose') {
      const pending = session.run('forever []\n');
      await until(() => workers[0]?.messages.some(message => message.type === 'begin'));
      session.dispose(); session.dispose();
      const result = await pending;
      check(result.reason === 'disposed' && workers[0].terminations === 1, 'dispose must settle and terminate once');
      let refused = false;
      try { await session.run('print 1\n'); } catch { refused = true; }
      check(refused && session.state === 'disposed', 'disposed sessions must refuse execution');
      observations.push({result, state: session.state});
    } else if (mode === 'initial-stop') {
      const pending = session.run('forever []\n');
      check(session.stop() && workers[0].terminations === 1, 'Stop during package loading must terminate');
      const restart = session.run('print 8\n');
      check((await pending).reason === 'stopped', 'startup Stop settles');
      check((await restart).status === 'ok' && text('stdout') === '8\n', 'startup Stop permits immediate restart');
    } else if (mode.startsWith('limit-')) {
      const source = mode === 'limit-turtle' ? 'forever [forward 1 right 1]\n' : 'forever [type "abcdefghij]\n';
      const result = await run(source);
      check(result.result.status === 'limit', 'resource saturation must report limit');
      if (mode === 'limit-output') check(result.stdout === 'abcdefghij' && result.result.deliveredOutputBytes === 10, 'console cap is independent');
      if (mode === 'limit-turtle') check(result.stdout === '' && result.result.turtleEvents === 5 && result.result.deliveredTurtleEvents <= 5, 'turtle cap is independent');
      if (mode === 'limit-count') check(result.result.reason === 'message-count', 'queue count saturation must have its own result');
      if (mode === 'limit-bytes') check(result.result.reason === 'message-bytes', 'queue bytes must have their own result');
      const envelopes = workers[0].messages.filter(message => ['begin', 'events', 'result'].includes(message.type));
      const bytes = envelopes.reduce((sum, message) => sum + new TextEncoder().encode(JSON.stringify(message)).length, 0);
      check(envelopes.length <= session.limits.maxMessages && bytes <= session.limits.maxMessageBytes, 'real posted queue must stay within both bounds');
      observations.push({messages: envelopes.length, serializedBytes: bytes});
    } else if (mode === 'missing-wasm') {
      const result = await run('print 1\n');
      check(result.result.status === 'error' && result.result.reason === 'package-load' && /pico-logo.wasm.*missing/.test(result.result.message), 'missing WASM must be a clear package error');
    }
    return {observations, diagnostics: {...session.diagnostics}, workers: workers.map(record => ({terminations: record.terminations, messages: record.messages}))};
  } finally { session.dispose(); }
}

let browser, context;
try {
  const {chromium} = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');
  browser = await chromium.launch({headless: true, ...(options.browser ? {executablePath: resolve(options.browser)} : {})});
  report.browser = browser.version();
  context = await browser.newContext({viewport: {width: 1280, height: 900}, serviceWorkers: 'block'});
  await context.route('**/*', route => {
    if (new URL(route.request().url()).origin !== origin) { external.push(route.request().url()); return route.abort(); }
    return route.continue();
  });
  await context.addInitScript(() => {
    const NativeWorker = Worker;
    globalThis.__logoQualificationWorkers = [];
    globalThis.Worker = class extends NativeWorker {
      constructor(...args) {
        super(...args); this.record = {messages: [], terminations: 0};
        globalThis.__logoQualificationWorkers.push(this.record);
        super.addEventListener('message', event => this.record.messages.push(event.data));
      }
      terminate() { this.record.terminations++; super.terminate(); }
    };
  });
  async function scenario(name, action) {
    const page = await context.newPage(), errors = [];
    page.on('pageerror', error => errors.push(String(error)));
    page.setDefaultTimeout(12000);
    let timer;
    try {
      const observed = await Promise.race([(async () => { await page.goto(origin + '/'); return action(page); })(),
        new Promise((_, reject) => { timer = setTimeout(() => reject(new Error('Scenario exceeded 15 seconds')), 15000); })]);
      assert.deepEqual(errors, [], 'no uncaught page errors');
      report.scenarios.push({name, status: 'passed', observed});
    } catch (error) { report.scenarios.push({name, status: 'failed', error: String(error.stack || error), pageErrors: errors}); }
    finally { clearTimeout(timer); await page.close(); }
  }
  const noCooperativeLimit = {maxPolls: 0, maxElapsedMs: 0};
  for (const mode of ['execution', 'errors', 'input-storage', 'drawing', 'stop-stale', 'dispose', 'initial-stop']) {
    await scenario(mode, page => page.evaluate(exercise, {mode, limits: noCooperativeLimit}));
  }
  for (const [mode, limits] of [['limit-output', {outputBytes: 10}], ['limit-turtle', {turtleEvents: 5}],
    ['limit-count', {maxMessages: 3, batchEvents: 1}], ['limit-bytes', {maxMessageBytes: 4096, batchBytes: 512}]]) {
    await scenario(mode, page => page.evaluate(exercise, {mode, limits: {...noCooperativeLimit, ...limits}}));
  }
  await scenario('rendered-ui-journey', async page => {
    const waitOutput = text => page.waitForFunction(expected => document.querySelector('#status').dataset.result === 'ok' && document.querySelector('#output').textContent === expected, text);
    for (const [source, expected] of [['print sum 10 11\n', '21\n'], ['print sum 8 9\n', '17\n']]) {
      await page.getByLabel('Logo source').fill(source); await page.getByRole('button', {name: 'Run', exact: true}).click(); await waitOutput(expected);
      assert.equal(await page.getByLabel('Logo source').inputValue(), source);
    }
    await page.getByLabel('Logo source').fill('forever [wait 1]\n');
    const before = await page.evaluate(() => __logoQualificationWorkers.flatMap(worker => worker.messages).filter(message => message.type === 'begin').length);
    await page.getByRole('button', {name: 'Run', exact: true}).click();
    await page.waitForFunction(count => __logoQualificationWorkers.flatMap(worker => worker.messages).filter(message => message.type === 'begin').length > count, before);
    const immediate = await page.evaluate(async () => {
      document.querySelector('#stop').click(); document.querySelector('#source').value = 'print 42\n'; document.querySelector('#run').click();
      await Promise.resolve(); await Promise.resolve();
      return {text: document.querySelector('#status').textContent, result: document.querySelector('#status').dataset.result};
    });
    assert.notEqual(immediate.text, 'Stopped', 'old cancelled result cannot overwrite the replacement UI'); await waitOutput('42\n');
    await page.getByLabel('Logo source').fill('forever [wait 1]\n'); await page.getByRole('button', {name: 'Run', exact: true}).click();
    const terminations = await page.evaluate(() => __logoQualificationWorkers.reduce((sum, worker) => sum + worker.terminations, 0));
    await page.getByRole('link', {name: 'About this harness'}).click(); await page.locator('#about').waitFor({state: 'visible'});
    assert.ok(await page.evaluate(count => __logoQualificationWorkers.reduce((sum, worker) => sum + worker.terminations, 0) > count, terminations), 'route disposal terminates its worker');
    await page.getByRole('link', {name: 'Return to the canvas'}).click(); await page.locator('#workspace').waitFor({state: 'visible'});
    assert.equal(await page.getByLabel('Logo source').inputValue(), 'forever [wait 1]\n');
    await page.getByLabel('Logo source').fill('print 9\n'); await page.getByRole('button', {name: 'Run', exact: true}).click(); await waitOutput('9\n');
    await page.getByRole('button', {name: 'Load square'}).click(); await page.getByRole('button', {name: 'Run', exact: true}).click(); await waitOutput('Square complete\n');
    if (options.screenshot) { await mkdir(dirname(resolve(options.screenshot)), {recursive: true}); await page.screenshot({path: resolve(options.screenshot), fullPage: true}); report.screenshot = basename(options.screenshot); }
    return {outputs: ['21\n', '17\n', '42\n', '9\n', 'Square complete\n'], immediateRestart: immediate,
      workers: await page.evaluate(() => __logoQualificationWorkers)};
  });
  blocked.add('/runtime/pico-logo.wasm');
  try { await scenario('missing-wasm', page => page.evaluate(exercise, {mode: 'missing-wasm'})); }
  finally { blocked.clear(); }
  assert.deepEqual(external, [], 'package must load and execute without any external request');
} catch (error) { report.infrastructureError = String(error.stack || error); }
finally {
  await context?.close(); await browser?.close(); await new Promise(resolve => server.close(resolve));
  for (const [path, original] of Object.entries(report.inputs)) {
    try {
      const bytes = await readFile(resolve(root, path));
      if (createHash('sha256').update(bytes).digest('hex') !== original.sha256) throw new Error('Qualification input changed: ' + path);
    } catch (error) { report.infrastructureError = String(error); }
  }
  report.finished = new Date().toISOString();
  report.passed = report.scenarios.filter(scenario => scenario.status === 'passed').length;
  report.failed = report.scenarios.filter(scenario => scenario.status === 'failed').length;
  report.status = report.infrastructureError ? 'blocked' : report.failed || report.scenarios.length !== 13 ? 'failed' : 'passed';
  await mkdir(dirname(resolve(options.report)), {recursive: true}); await writeFile(resolve(options.report), JSON.stringify(report, null, 2) + '\n');
  console.log(JSON.stringify({passed: report.passed, failed: report.failed, infrastructureError: report.infrastructureError, report: options.report}));
  if (report.failed || report.infrastructureError || report.scenarios.length !== 13) process.exitCode = 1;
}
