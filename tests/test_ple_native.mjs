// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import test from 'node:test';
import {fileURLToPath} from 'node:url';
import {checkPleFixtures} from './ple_fixtures.mjs';

const binary = process.env.PICO_LOGO_CLI || fileURLToPath(new URL('../build-host/logo', import.meta.url));

test('pinned PLE fixtures through the native file CLI', async t => {
  await checkPleFixtures(t, path => {
    const result = spawnSync(binary, [path], {encoding: 'utf8', timeout: 10000, input: ''});
    if (result.error) throw result.error;
    assert.equal(result.signal, null);
    return {...result, sourceLabel: path};
  });
});
