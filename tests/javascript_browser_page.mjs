// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
import {LogoApplicationRunner} from './js-application.mjs';
import {runLogo as draw} from './squares.mjs';
import {runLogo as drawPalette} from './palette.mjs';
import {runLogo as drawSetpos} from './setpos.mjs';
import {runLogo as drawWrap} from './wrap-viewport.mjs';
import {runLogo as drawStars} from './stars.mjs';
import {runLogo as wrapProbe} from './wrap-probe.mjs';
import {runLogo as drawRandom} from './random.mjs';
import {runLogo as drawRandomHost} from './random-host.mjs';
import {runLogo as runWhile} from './startup-while.mjs';
import {runLogo as runBefore} from './startup-before.mjs';
import {runLogo as runFirst} from './startup-first.mjs';
import {runLogo as runReverse} from './startup-reverse.mjs';
import {runLogo as runReverseBytes} from './reverse-bytes.mjs';
import {runLogo as runFput} from './startup-fput.mjs';
import {runLogo as runFputBytes} from './fput-bytes.mjs';
import {runLogo as runButfirst} from './startup-butfirst.mjs';
import {runLogo as runSort} from './startup-sort.mjs';
import {runLogo as drawStartup} from './startup-drawing.mjs';
import {runLogo as runButfirstBytes} from './butfirst-bytes.mjs';
import {runLogo as runWhileInput} from './while-input.mjs';
import parcelInputs from './parcel-inputs.mjs';

async function replay() {
  if (globalThis.inlineScriptRan) throw new Error('CSP permitted the inline control script');
  const runner = new LogoApplicationRunner();
  const workers = [];
  globalThis.Worker = class extends Worker {
    constructor(...args) { super(...args); workers.push(this); }
    terminate() { this.terminated = true; super.terminate(); }
  };

  function run(name, handlers, stdin, viewport) {
    return runner.run('./' + name + '.mjs', event => {
      if (!Object.hasOwn(handlers, event.type)) throw new Error('Unexpected ' + event.type + ' from ' + name);
      handlers[event.type](event.value);
    }, {stdin, viewport});
  }

  const consoleRun = (name, stdin) => {
    let text = '';
    return run(name, {write: part => { text += part; }}, stdin)
      .then(status => ({status, text}));
  };
  const consoleResult = await consoleRun('semantics');
  const predicates = await consoleRun('predicates');
  const item = await consoleRun('item');
  const computedLists = await consoleRun('computed-lists');
  const startupInt = await consoleRun('startup-int');
  const startupAbs = await consoleRun('startup-abs');
  const startupSin = await consoleRun('startup-sin');
  const startupRemainder = await consoleRun('startup-remainder');
  const startupWhile = await consoleRun('startup-while');
  const startupBefore = await consoleRun('startup-before');
  const startupFirst = await consoleRun('startup-first');
  const startupReverse = await consoleRun('startup-reverse');
  const startupFput = await consoleRun('startup-fput');
  const startupButfirst = await consoleRun('startup-butfirst');
  const startupSort = await consoleRun('startup-sort');
  const butfirstInput = new Uint8Array([0x80, 120, 0xff, 10, 108, 97, 116, 101, 114, 10]);
  const butfirstByteWorker = await consoleRun('butfirst-bytes', butfirstInput);
  const tailReplays = {};
  for (const [name, program] of [['startup-butfirst', runButfirst], ['startup-sort', runSort],
    ['butfirst-bytes', runButfirstBytes]]) {
    tailReplays[name] = [];
    for (let replay = 0; replay < 2; replay++) {
      let text = '', offset = 0;
      const diagnostics = [];
      const status = program({write: part => { text += part; },
        readByte: () => offset < butfirstInput.length ? butfirstInput[offset++] : -1,
        diagnostic: event => diagnostics.push(event)});
      tailReplays[name].push({status, text, diagnostics});
    }
  }
  const fputReplays = [], fputByteReplays = [];
  const fputInput = new Uint8Array([0x81, 0xff, 1, 65, 13, 10, 10]);
  const fputByteWorker = await consoleRun('fput-bytes', fputInput);
  for (let replay = 0; replay < 2; replay++) {
    let text = '', offset = 0, byteText = '';
    const diagnostics = [], byteDiagnostics = [];
    const status = runFput({write: part => { text += part; },
      diagnostic: event => diagnostics.push(event)});
    fputReplays.push({status, text, diagnostics});
    const byteStatus = runFputBytes({write: part => { byteText += part; },
      readByte: () => offset < fputInput.length ? fputInput[offset++] : -1,
      diagnostic: event => byteDiagnostics.push(event)});
    fputByteReplays.push({status: byteStatus, text: byteText, diagnostics: byteDiagnostics});
  }
  const reverseReplays = [];
  const reverseInput = new Uint8Array([0x81, 0xff, 1, 65, 13, 10, 10]);
  const reverseByteWorker = await consoleRun('reverse-bytes', reverseInput);
  const reverseByteReplays = [];
  for (let replay = 0; replay < 2; replay++) {
    let text = '';
    const diagnostics = [];
    const status = runReverse({write: part => { text += part; },
      diagnostic: event => diagnostics.push(event)});
    reverseReplays.push({status, text, diagnostics});
    let offset = 0, byteText = '';
    const byteDiagnostics = [];
    const byteStatus = runReverseBytes({write: part => { byteText += part; },
      readByte: () => offset < reverseInput.length ? reverseInput[offset++] : -1,
      diagnostic: event => byteDiagnostics.push(event)});
    reverseByteReplays.push({status: byteStatus, text: byteText, diagnostics: byteDiagnostics});
  }
  const firstReplays = [];
  for (let replay = 0; replay < 2; replay++) {
    let text = '';
    const diagnostics = [];
    const status = runFirst({write: part => { text += part; },
      diagnostic: event => diagnostics.push(event)});
    firstReplays.push({status, text, diagnostics});
  }
  const beforeReplays = [];
  for (let replay = 0; replay < 2; replay++) {
    let text = '';
    const diagnostics = [];
    const status = runBefore({write: part => { text += part; },
      diagnostic: event => diagnostics.push(event)});
    beforeReplays.push({status, text, diagnostics});
  }
  const whileReplays = [], whileLifecycle = [];
  function observeWhile(program, input) {
    let text = '', offset = 0, polls = 0;
    const diagnostics = [];
    const status = program({write: part => { text += part; },
      readByte: () => offset < input.length ? input.charCodeAt(offset++) : -1,
      cancelled: () => ++polls === 100,
      diagnostic: event => diagnostics.push(event)});
    return {status, text, diagnostics};
  }
  for (let replay = 0; replay < 2; replay++) {
    let text = '';
    const diagnostics = [];
    const status = runWhile({write: part => { text += part; },
      diagnostic: event => diagnostics.push(event)});
    whileReplays.push({status, text, diagnostics});
    for (const input of ['true\n', 'blue\n', 'FaLsE\n']) {
      whileLifecycle.push(observeWhile(runWhileInput, input));
    }
  }
  const sinEvents = [];
  const sinStatus = await run('startup-sin-angles', {turtle: event => sinEvents.push(event)});
  const startupSinAngles = {status: sinStatus, events: sinEvents};
  const random = await consoleRun('random');

  function observeRandom(program, randomU32) {
    let text = '', draws = 0;
    const diagnostics = [];
    const status = program({write: part => { text += part; },
      randomU32: randomU32 && (() => { draws++; return randomU32(); }),
      diagnostic: event => diagnostics.push(event)});
    return {status, text, draws, diagnostics};
  }
  const randomReplays = [];
  for (let replay = 0; replay < 2; replay++) {
    randomReplays.push(observeRandom(drawRandom, () => false));
  }
  const randomHostFailures = [observeRandom(drawRandomHost), observeRandom(drawRandomHost, () => false),
    observeRandom(drawRandomHost, () => { throw new Error('Entropy provider unavailable'); })];
  // The same module must request fresh host entropy even after an earlier run seeded it.
  const randomHost = [0x89abcdef, 0x12345678, 0xffffffff].map(word =>
    observeRandom(drawRandomHost, () => word));

  // Import the production worker under a deterministic browser entropy provider.
  const randomWorker = await new Promise((resolve, reject) => {
    const worker = new Worker(new URL('./fixed-entropy-worker.mjs', location.href), {type: 'module'});
    let text = '', draws = 0;
    const diagnostics = [];
    worker.onerror = event => { worker.terminate(); reject(new Error(event.message)); };
    worker.onmessage = ({data}) => {
      switch (data.type) {
      case 'entropy': draws++; break;
      case 'write': text += data.value; break;
      case 'diagnostic': diagnostics.push(data.value); break;
      case 'done':
        worker.terminate();
        resolve({status: data.status, text, draws, diagnostics});
        break;
      default:
        worker.terminate();
        reject(new Error(data.message || 'Unexpected entropy worker event ' + data.type));
      }
    };
    worker.postMessage({url: new URL('./random-host.mjs', location.href).href, stdin: new Uint8Array()});
  });
  const languageFailures = {};
  for (const name of ['int', 'abs', 'sin', 'remainder', 'remainder-zero', 'before', 'before-right', 'first-list', 'first-word', 'reverse', 'fput', 'fput-element',
    'butfirst-list', 'butfirst-word', 'butfirst-unset', 'startup-arc', 'while', 'while-no-output',
    'while-nested-no-output', 'random', 'rerandom', 'background', 'pen', 'setpos', 'setpos-short', 'setpos-bounds']) {
    let text = '';
    const diagnostics = [], events = [];
    const status = await run(name + '-failure', {write: part => { text += part; },
      diagnostic: event => diagnostics.push(event), turtle: event => events.push(event)});
    languageFailures[name] = {status, text, diagnostics, events};
  }
  function observeWrap(viewport, action) {
    const events = [], diagnostics = [];
    const status = wrapProbe({viewport,
      turtle: e => { events.push(e.kind); return !(action === 'reject' && e.kind === 'line'); },
      cancelled: () => action === 'cancel' && events.length > 0,
      diagnostic: e => diagnostics.push(e)});
    return {status, events, diagnostics};
  }
  const viewport = {width: 320, height: 320};
  const workerEvents = [], workerDiagnostics = [];
  const workerStatus = await run('wrap-probe', {
    turtle: e => workerEvents.push(e.kind), diagnostic: e => workerDiagnostics.push(e)
  }, undefined, {width: () => 320, height: 320});
  const wrapLifecycle = {
    workerInvalid: {status: workerStatus, events: workerEvents, diagnostics: workerDiagnostics},
    missing: observeWrap(), invalid: observeWrap({width: 320, height: 1.5}),
    rejected: observeWrap(viewport, 'reject'), cancelled: observeWrap(viewport, 'cancel'),
    fresh: observeWrap(viewport)
  };
  const drawings = {};
  for (const [name, program, size] of [['wrap-viewport', drawWrap, viewport], ['stars', drawStars],
    ['startup-drawing', drawStartup]]) {
    const events = [];
    const status = await run(name, {turtle: event => events.push(event)}, undefined, size);
    drawings[name] = {status, events};
    for (let i = 0; i < 2; i++) {
      const replayed = [];
      if (program({viewport: size, turtle: e => replayed.push(e)}) !== 0 ||
          JSON.stringify(replayed) !== JSON.stringify(events)) throw new Error('Inconsistent replay of ' + name);
    }
  }
  const startupLifecycle = {};
  for (const action of ['cancel', 'reject', 'fresh']) {
    const diagnostics = [], events = [];
    let text = '', strokes = 0;
    const status = drawStartup({write: part => { text += part; },
      turtle: event => { events.push(event); if (event.kind === 'line') strokes++;
        return !(action === 'reject' && event.kind === 'line'); },
      cancelled: () => action === 'cancel' && strokes === 3,
      diagnostic: error => diagnostics.push(error)});
    if (action === 'fresh' && JSON.stringify(events) !== JSON.stringify(drawings['startup-drawing'].events))
      throw new Error('Startup drawing state leaked after cancellation or rejection');
    startupLifecycle[action] = {status, text, strokes, diagnostics};
  }
  const paletteEvents = [];
  const paletteStatus = await run('palette', {turtle: event => paletteEvents.push(event)});
  const palette = {status: paletteStatus, events: paletteEvents};
  for (let i = 0; i < 2; i++) {
    const replayed = [];
    if (drawPalette({turtle: event => { replayed.push(event); }}) !== 0 ||
        JSON.stringify(replayed) !== JSON.stringify(paletteEvents)) throw new Error('Palette state leaked between runs');
  }
  const setposEvents = [];
  const setposStatus = await run('setpos', {turtle: event => setposEvents.push(event)});
  const setpos = {status: setposStatus, events: setposEvents};
  for (let i = 0; i < 2; i++) {
    const replayed = [];
    if (drawSetpos({turtle: event => { replayed.push(event); }}) !== 0 ||
        JSON.stringify(replayed) !== JSON.stringify(setposEvents)) throw new Error('SETPOS state leaked between runs');
  }
  const itemDiagnostics = [];
  const itemFailure = await run('item-failure', {diagnostic: event => itemDiagnostics.push(event)});
  const hello = await consoleRun('hello');
  let squareText = '';
  const squareEvents = [];
  const squareStatus = await run('square', {
    turtle: event => squareEvents.push(event), write: text => { squareText += text; }
  });
  const square = {status: squareStatus, text: squareText, events: squareEvents};
  const fullscreenEvents = [];
  const fullscreenStatus = await run('fullscreen', {turtle: event => fullscreenEvents.push(event.kind)});
  if (fullscreenStatus !== 0 || fullscreenEvents.join(' ') !== 'clear pose pose fullscreen') {
    throw new Error('CS FS returned ' + fullscreenStatus + ' with events ' + fullscreenEvents.join(' '));
  }
  const windowEvents = [];
  const windowStatus = await run('window', {turtle: event => windowEvents.push(event)});
  const windowKinds = windowEvents.map(event => event.kind).join(' ');
  if (windowStatus !== 0 || windowKinds !== 'clear pose pose fullscreen window') {
    throw new Error('CS FS WINDOW returned ' + windowStatus + ' with events ' + windowKinds);
  }
  const expectedWindow = {...windowEvents.at(-2), kind: 'window'};
  if (JSON.stringify(windowEvents.at(-1)) !== JSON.stringify(expectedWindow)) {
    throw new Error('WINDOW changed the turtle state after FS');
  }
  const events = [];
  const drawing = await run('squares', {turtle: event => events.push(event)});
  // Import once and call the same generated function twice without replacing the realm.
  for (let i = 0; i < 2; i++) {
    const replayed = [];
    if (draw({turtle: event => { replayed.push(event); }}) !== 0 ||
        JSON.stringify(replayed) !== JSON.stringify(events)) throw new Error('Drawing state leaked between runs');
  }

  const diagnostics = [];
  let prefix = '';
  const failure = await run('failure', {
    write: text => { prefix += text; }, diagnostic: event => diagnostics.push(event)
  });

  let marker = '', markOccupied;
  const occupied = new Promise(resolve => { markOccupied = resolve; });
  const encode = text => new TextEncoder().encode(text);
  const busy = run('occupied', {write: text => {
    marker += text;
    if (marker === 'occupied\n') markOccupied();
  }}, encode('occupied\nleft over\n')).then(status => status, error => error.name);
  await Promise.race([occupied, busy.then(status => { throw new Error('Loop exited before Stop: ' + status); })]);
  const retired = workers.at(-1), lateMessage = retired.onmessage, lateError = retired.onerror;
  if (!runner.stop() || !retired.terminated) throw new Error('Stop did not terminate the occupied worker');
  // Read only the supplied subview. Edits by the caller after run() must have no effect.
  const padded = encode('ignore\n' + parcelInputs.balanced + 'extra reply\n');
  const fresh = consoleRun('parcel', padded.subarray(7));
  padded.fill(0);
  if (workers.at(-1) === retired) throw new Error('Restart reused the retired worker');
  // Force deliveries captured before Stop through the real retired handlers.
  for (const data of [{type: 'write', value: 'STALE'}, {type: 'done', status: -1}]) {
    lateMessage.call(retired, new MessageEvent('message', {data}));
  }
  lateError.call(retired, new ErrorEvent('error', {message: 'retired worker error'}));
  const stopped = await busy;
  const parcel = {balanced: await fresh, eof: await consoleRun('parcel')};
  for (const name of ['invalid', 'uneven']) parcel[name] = await consoleRun('parcel', encode(parcelInputs[name]));
  const badInput = await consoleRun('parcel', 'blue').then(() => '', e => e.name);

  let whileText = '', enterWhile;
  const whileEntered = new Promise(resolve => { enterWhile = resolve; });
  const whileBusy = run('while-loop', {write: text => {
    whileText += text;
    if (whileText === 'while\n') enterWhile();
  }}).then(status => status, error => error.name);
  await Promise.race([whileEntered, whileBusy.then(status => { throw new Error('WHILE exited before Stop: ' + status); })]);
  const whileRetired = workers.at(-1), whileLateMessage = whileRetired.onmessage, whileLateError = whileRetired.onerror;
  if (!runner.stop() || !whileRetired.terminated) throw new Error('Stop did not terminate empty WHILE');
  const afterWhile = consoleRun('startup-while');
  const freshWorker = workers.at(-1) !== whileRetired;
  for (const data of [{type: 'write', value: 'STALE'}, {type: 'done', status: -1}]) {
    whileLateMessage.call(whileRetired, new MessageEvent('message', {data}));
  }
  whileLateError.call(whileRetired, new ErrorEvent('error', {message: 'retired WHILE worker error'}));
  const whileStopped = {status: await whileBusy, text: whileText, freshWorker, restarted: await afterWhile};
  let startupStrokes = 0, enterStartup;
  const startupEntered = new Promise(resolve => { enterStartup = resolve; });
  const startupBusy = run('startup-drawing-loop', {turtle: event => {
    if (event.kind === 'line' && ++startupStrokes === 1) enterStartup();
  }}).then(status => status, error => error.name);
  await Promise.race([startupEntered, startupBusy.then(status => {
    throw new Error('Startup drawing exited before Stop: ' + status);
  })]);
  const startupRetired = workers.at(-1), startupLateMessage = startupRetired.onmessage,
    startupLateError = startupRetired.onerror;
  if (!runner.stop() || !startupRetired.terminated) throw new Error('Stop did not terminate startup drawing');
  const restartedEvents = [];
  const afterStartup = run('startup-drawing', {turtle: event => restartedEvents.push(event)});
  const startupFreshWorker = workers.at(-1) !== startupRetired;
  for (const data of [{type: 'turtle', value: {kind: 'line', stale: true}},
    {type: 'diagnostic', value: {message: 'STALE'}}, {type: 'done', status: -1}]) {
    startupLateMessage.call(startupRetired, new MessageEvent('message', {data}));
  }
  startupLateError.call(startupRetired, new ErrorEvent('error', {message: 'retired startup worker error'}));
  const startupStopped = {status: await startupBusy, strokes: startupStrokes, freshWorker: startupFreshWorker,
    restarted: {status: await afterStartup, events: restartedEvents.length}};
  if (JSON.stringify(restartedEvents) !== JSON.stringify(drawings['startup-drawing'].events))
    throw new Error('Restarted startup drawing retained stale deliveries or turtle state');
  return {consoleResult, predicates, item, computedLists, startupInt, startupAbs, startupSin, startupRemainder, startupWhile,
    whileReplays, whileLifecycle, whileStopped, startupBefore, beforeReplays, startupFirst, firstReplays,
    startupReverse, reverseReplays, reverseByteWorker, reverseByteReplays, startupSinAngles,
    startupFput, fputReplays, fputByteWorker, fputByteReplays,
    startupButfirst, startupSort, butfirstByteWorker, tailReplays,
    random, randomReplays, randomHost, randomHostFailures, randomWorker, palette, setpos, languageFailures,
    drawings, wrapLifecycle, startupLifecycle, startupStopped,
    itemFailure, itemDiagnostics, hello, square, drawing, events, failure, prefix, diagnostics,
    stopped, marker, parcel, badInput};
}

try {
  document.body.textContent = JSON.stringify({result: await replay()});
} catch (error) {
  document.body.textContent = JSON.stringify({error: String(error.stack || error)});
}
document.body.dataset.finished = 'yes';
