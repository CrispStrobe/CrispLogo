// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
import {LogoApplicationRunner} from './js-application.mjs';
import {runLogo as draw} from './squares.mjs';
import {runLogo as drawPalette} from './palette.mjs';
import {runLogo as drawSetpos} from './setpos.mjs';
import {runLogo as drawRandom} from './random.mjs';
import {runLogo as drawRandomHost} from './random-host.mjs';
import parcelInputs from './parcel-inputs.mjs';

async function replay() {
  if (globalThis.inlineScriptRan) throw new Error('CSP permitted the inline control script');
  const runner = new LogoApplicationRunner();
  const workers = [];
  globalThis.Worker = class extends Worker {
    constructor(...args) { super(...args); workers.push(this); }
    terminate() { this.terminated = true; super.terminate(); }
  };

  function run(name, handlers, stdin) {
    return runner.run('./' + name + '.mjs', event => {
      if (!Object.hasOwn(handlers, event.type)) throw new Error('Unexpected ' + event.type + ' from ' + name);
      handlers[event.type](event.value);
    }, {stdin});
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
  for (const name of ['int', 'abs', 'sin', 'remainder', 'remainder-zero', 'random', 'rerandom', 'background', 'pen', 'setpos', 'setpos-short', 'setpos-bounds']) {
    let text = '';
    const diagnostics = [], events = [];
    const status = await run(name + '-failure', {write: part => { text += part; },
      diagnostic: event => diagnostics.push(event), turtle: event => events.push(event)});
    languageFailures[name] = {status, text, diagnostics, events};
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
  return {consoleResult, predicates, item, computedLists, startupInt, startupAbs, startupSin, startupRemainder, startupSinAngles,
    random, randomReplays, randomHost, randomHostFailures, randomWorker, palette, setpos, languageFailures,
    itemFailure, itemDiagnostics, hello, square, drawing, events, failure, prefix, diagnostics,
    stopped, marker, parcel, badInput};
}

try {
  document.body.textContent = JSON.stringify({result: await replay()});
} catch (error) {
  document.body.textContent = JSON.stringify({error: String(error.stack || error)});
}
document.body.dataset.finished = 'yes';
