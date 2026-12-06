// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
import {LogoApplicationRunner} from './js-application.mjs';
import {runLogo as draw} from './squares.mjs';

async function replay() {
  if (globalThis.inlineScriptRan) throw new Error('CSP permitted the inline control script');
  const runner = new LogoApplicationRunner();
  const workers = [];
  globalThis.Worker = class extends Worker {
    constructor(...args) { super(...args); workers.push(this); }
    terminate() { this.terminated = true; super.terminate(); }
  };

  function run(name, handlers) {
    return runner.run('./' + name + '.mjs', event => {
      if (!Object.hasOwn(handlers, event.type)) throw new Error('Unexpected ' + event.type + ' from ' + name);
      handlers[event.type](event.value);
    });
  }

  const consoleRun = name => {
    let text = '';
    return run(name, {write: part => { text += part; }})
      .then(status => ({status, text}));
  };
  const consoleResult = await consoleRun('semantics');
  const predicates = await consoleRun('predicates');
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
  const busy = run('occupied', {write: text => {
    marker += text;
    if (marker === 'occupied\n') markOccupied();
  }}).then(status => status, error => error.name);
  await Promise.race([occupied, busy.then(status => { throw new Error('Loop exited before Stop: ' + status); })]);
  const retired = workers.at(-1), lateMessage = retired.onmessage, lateError = retired.onerror;
  if (!runner.stop() || !retired.terminated) throw new Error('Stop did not terminate the occupied worker');
  const fresh = consoleRun('semantics');
  if (workers.at(-1) === retired) throw new Error('Restart reused the retired worker');
  // Force deliveries captured before Stop through the real retired handlers.
  for (const data of [{type: 'write', value: 'STALE'}, {type: 'done', status: -1}]) {
    lateMessage.call(retired, new MessageEvent('message', {data}));
  }
  lateError.call(retired, new ErrorEvent('error', {message: 'retired worker error'}));
  const stopped = await busy, replacement = await fresh;
  return {consoleResult, predicates, hello, square, drawing, events, failure, prefix, diagnostics, stopped, marker, replacement};
}

try {
  document.body.textContent = JSON.stringify({result: await replay()});
} catch (error) {
  document.body.textContent = JSON.stringify({error: String(error.stack || error)});
}
document.body.dataset.finished = 'yes';
