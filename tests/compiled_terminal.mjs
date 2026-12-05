// Copyright 2026 CrispLogo contributors. MIT; see LICENSE.
import assert from 'node:assert/strict';
import {join} from 'node:path';

// Run in the ordinary, unisolated page after the existing scripted-input suite.
export async function checkInputIsolation(sha256) {
  if (crossOriginIsolated) throw Error('Expected ordinary hosting');
  const {CompiledLogoRunner} = await import('./compiled_runner.mjs');
  const bytes = await (await fetch('./archived-parcel.wasm')).arrayBuffer();
  let prompts = 0;
  try {
    await new CompiledLogoRunner().run(bytes, {sha256, onInput() { prompts++; return null; }});
  } catch (error) {
    if (!/cross.origin isolat/i.test(error.message) || prompts) throw error;
    return error.message;
  }
  throw Error('Live input was accepted without isolation');
}

export async function replayLiveTerminal(page, directory, modules, scenarios) {
  const events = [];
  const select = async name => {
    await page.locator('#application').setInputFiles(join(directory, name + '.wasm'));
    await page.locator('#sha256').fill(modules[name].sha256);
  };
  await select('archived-parcel');
  const output = page.locator('#output');
  const reply = page.locator('#reply');
  const statusIs = text => page.waitForFunction(text =>
    document.querySelector('#status').textContent === text, text, {timeout: 10000});
  const prompt = weight => `Parcel weight ${weight} Choose blue or gold.\n`;
  const atPrompt = async weight => {
    await page.waitForFunction(expected => !document.querySelector('#reply').disabled &&
      document.querySelector('#output').textContent.endsWith(expected), prompt(weight), {timeout: 10000});
  };
  // Leave a partially typed line in a live read. It must not persist into the next run.
  await page.locator('#run').click();
  await atPrompt(2);
  await reply.pressSequentially('unfinished');
  await page.locator('#stop').click();
  await statusIs('Stopped');
  assert.ok(await reply.isDisabled());
  for (const {name, stdin, stdout} of [...scenarios, {name: 'blank', stdin: '\n',
    stdout: scenarios.find(s => s.name === 'eof').stdout}]) {
    await page.locator('#run').click();
    await atPrompt(2);
    assert.equal(await reply.inputValue(), '');
    const answers = stdin.split('\n').slice(0, -1);
    if (answers.length === 0) {
      await page.locator('#eof').click();
    } else {
      for (const [i, answer] of answers.entries()) {
        await atPrompt(i + 2);
        if (name === 'balanced' && i === 0) {
          // A UTF-8 line one byte over the allowed payload stays editable.
          await reply.fill('é'.repeat(2048));
          await reply.press('Enter');
          assert.match(await page.locator('#status').textContent(), /4095/);
          assert.ok(await reply.isEnabled());
          await reply.fill('');
        }
        if (answer) await reply.pressSequentially(answer);
        await reply.press('Enter');
      }
    }
    await statusIs('Finished with status 0');
    assert.equal(await output.textContent(), stdout, name);
    events.push({name, replies: answers.length, stdoutBytes: Buffer.byteLength(stdout)});
  }
  // Parcel intentionally ends on either an empty word or EOF. A second Logo
  // application reports the type of each READWORD result to distinguish them.
  await select('terminal-readword');
  await page.locator('#run').click();
  await statusIs('Waiting for input');
  await reply.press('Enter');
  await page.waitForFunction(() => document.querySelector('#output').textContent === 'false\n' &&
    !document.querySelector('#eof').disabled, undefined, {timeout: 10000});
  await page.locator('#eof').click();
  await statusIs('Finished with status 0');
  const readwordTypes = await output.textContent();
  assert.equal(readwordTypes, 'false\ntrue\n');
  return {stoppedAt: prompt(2).trim(), replays: events, listPredicatesForBlankAndEOF: readwordTypes};
}

// Serialized into an isolated page; all WASI code below runs inside real module workers.
export async function exerciseLiveInput({sha256, liveProbeHash, eof}) {
  const {CompiledLogoRunner} = await import('./compiled_runner.mjs');
  const load = async name => (await fetch('./' + name + '.wasm')).arrayBuffer();
  const bytes = await load('archived-parcel'), probe = await load('live-input');
  const runner = new CompiledLogoRunner();
  const check = (value, message) => { if (!value) throw Error(message); };
  const decode = bytes => new TextDecoder('utf-8', {fatal: true}).decode(bytes);
  const run = options => runner.run(bytes, {sha256, ...options});
  let timer;
  async function verify() {
    // Deliver an already pending reply after the replacement starts waiting.
    let resolveOld, inputStarted, oldSignal;
    const awaitingOld = new Promise(resolve => { inputStarted = resolve; });
    const old = run({onInput(signal) {
      oldSignal = signal;
      inputStarted();
      return new Promise(resolve => { resolveOld = resolve; });
    }}).then(() => 'unexpected completion', error => error.name);
    await Promise.race([awaitingOld, old.then(outcome => { throw Error(outcome); })]);
    check(runner.stop() && oldSignal.aborted, 'Stop failed to retire the pending input callback');
    let requests = 0;
    const fresh = await run({onInput() {
      if (++requests !== 1) throw Error('Unexpected input request after EOF');
      resolveOld(new TextEncoder().encode('blue\n'));
      return null;
    }});
    check(await old === 'AbortError' && fresh.status === 0 && !fresh.stderr.length &&
      decode(fresh.stdout) === eof && requests === 1, 'Retired input corrupted the fresh EOF run');

    const errors = [];
    for (const [callback, expected] of [
      [() => new Uint8Array(4097), /4096/], [() => new Uint8Array(), /4096/],
      [() => 'blue', /Uint8Array/], [() => Promise.reject(Error('input disconnected')), /input disconnected/]
    ]) {
      const message = await run({onInput: callback}).then(() => '', error => error.message);
      check(expected.test(message), 'Wrong live input failure: ' + message);
      errors.push(message);
    }

    const sizes = [4096, 3];
    let offset = 0, reads = 0, marker = '';
    const binary = await runner.run(probe, {sha256: liveProbeHash,
      onOutput(fd, chunk) {
        check(fd === 1, 'WASI probe wrote an error');
        marker += decode(chunk);
      },
      onInput() {
        check(marker === 'ready\n', 'Zero-length or invalid read consumed input');
        if (reads === sizes.length) { reads++; return null; }
        check(reads < sizes.length, 'EOF requested more than once');
        return Uint8Array.from({length: sizes[reads++]}, () => offset++ % 251);
      }
    });
    check(binary.status === 0 && reads === 3, 'Binary WASI input failed with status ' + binary.status);
    return {stopped: 'AbortError', lateReply: 'ignored', recovered: true, errors,
      binary: {sha256: liveProbeHash, chunkBytes: sizes, requestsIncludingEOF: reads}};
  }
  try {
    return await Promise.race([verify(), new Promise((_, reject) => {
      timer = setTimeout(() => reject(Error('Live input lifecycle timed out')), 15000);
    })]);
  } finally {
    clearTimeout(timer);
    runner.stop();
  }
}
