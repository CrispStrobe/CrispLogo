// Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
// Playwright serializes this function into the page. Every worker and application is real.
export async function exerciseCompiledWorker({modules, balanced, eof, squareSVG}) {
  const {CompiledLogoRunner} = await import(new URL('./compiled_runner.mjs', location.href));
  const bytes = {};
  for (const name of ['occupied-loop', 'archived-parcel', 'archived-square']) {
    const response = await fetch('./' + name + '.wasm');
    if (!response.ok) throw Error('Missing module ' + name);
    bytes[name] = new Uint8Array(await response.arrayBuffer());
  }
  const encode = text => new TextEncoder().encode(text);
  const decode = data => new TextDecoder('utf-8', {fatal: true}).decode(data);
  const check = (value, message) => { if (!value) throw Error(message); };
  const runner = new CompiledLogoRunner();
  const run = (name, options = {}) => runner.run(bytes[name], {sha256: modules[name].sha256, ...options});
  const workers = [];
  const RealWorker = globalThis.Worker;
  globalThis.Worker = class extends RealWorker {
    terminations = 0;
    constructor(...args) { super(...args); workers.push(this); }
    terminate() { this.terminations++; super.terminate(); }
  };

  async function exercise() {
    let occupiedOutput = '', replacementOutput = '', observedMarker;
    const marker = new Promise(resolve => { observedMarker = resolve; });
    const occupied = run('occupied-loop', {stdin: encode('first\nred\n'), onOutput(fd, chunk) {
      check(fd === 1, 'occupied program wrote to stderr');
      occupiedOutput += decode(chunk);
      if (occupiedOutput === 'occupied\n') observedMarker();
    }}).then(() => 'completed', error => error.name);
    await Promise.race([marker, occupied.then(outcome => { throw Error('Loop exited before Stop: ' + outcome); })]);
    const retired = workers[0], lateMessage = retired.onmessage, lateError = retired.onerror;
    check(runner.stop() && retired.terminations === 1, 'Stop must terminate the occupied worker synchronously');
    // Start Parcel before awaiting the stopped result. Leave an extra reply unread.
    const replacement = run('archived-parcel', {stdin: encode(balanced.stdin + 'red\n'),
      onOutput(fd, chunk) {
        check(fd === 1, 'unexpected Parcel stderr');
        replacementOutput += decode(chunk);
      }});
    check(workers.length === 2, 'restart must create a fresh worker');
    // Call the exact retired handlers retained before Stop to model already-queued deliveries.
    for (const data of [
      {type: 'output', fd: 1, bytes: encode('STALE')},
      {type: 'done', result: {status: 9, stdout: encode('STALE'), stderr: encode('')}},
      {type: 'error', message: 'retired worker failed'}
    ]) lateMessage.call(retired, new MessageEvent('message', {data}));
    lateError.call(retired, new ErrorEvent('error', {message: 'retired worker crashed'}));
    check(await occupied === 'AbortError', 'stopped run must reject with AbortError');
    const parcel = await replacement;
    check(occupiedOutput === 'occupied\n' && replacementOutput === balanced.stdout &&
      parcel.status === 0 && decode(parcel.stdout) === balanced.stdout && !parcel.stderr.length,
      'late deliveries corrupted the stopped run or its replacement');
    const fresh = await run('archived-parcel');
    check(fresh.status === 0 && decode(fresh.stdout) === eof.stdout && !fresh.stderr.length,
      'fresh Parcel must start with empty stdin and its first prompt');

    let unverifiedBytes = 0, hashError = '';
    try {
      await run('archived-square', {sha256: modules['archived-parcel'].sha256,
        onOutput(fd, chunk) { unverifiedBytes += chunk.length; }});
    } catch (error) { hashError = error.message; }
    check(/sha-?256|hash|digest/i.test(hashError) && unverifiedBytes === 0, 'wrong hash must fail before output');
    const squareConsole = 'Square complete\n';
    const budget = encode(squareSVG).length + encode(squareConsole).length;
    let streamed = 0, budgetError = '';
    try {
      await run('archived-square', {maxOutputBytes: budget - 1,
        onOutput(fd, chunk) { streamed += chunk.length; }});
    } catch (error) { budgetError = error.message; }
    check(/output limit/i.test(budgetError) && streamed <= budget - 1, 'over-limit bytes must not reach the parent');
    const streams = ['', ''];
    const square = await run('archived-square', {maxOutputBytes: budget,
      onOutput(fd, chunk) { streams[fd - 1] += decode(chunk); }});
    check(square.status === 0 && decode(square.stdout) === squareSVG && decode(square.stderr) === squareConsole &&
      streams[0] === squareSVG && streams[1] === squareConsole, 'square must replay its exact SVG and console bytes');
    check(workers.every(worker => worker.terminations === 1) && !runner.stop(), 'every finished worker must be retired');
    return {occupiedOutput, stopped: 'AbortError', retiredDeliveries: 4,
      parcel: ['balanced with unused reply', 'fresh EOF'], hashError, budgetError, squareOutputBytes: budget};
  }

  let timer;
  try {
    return await Promise.race([exercise(), new Promise((_, reject) => {
      timer = setTimeout(() => reject(Error('Compiled worker lifecycle timed out')), 15000);
    })]);
  } finally {
    clearTimeout(timer);
    runner.stop();
    globalThis.Worker = RealWorker;
  }
}
