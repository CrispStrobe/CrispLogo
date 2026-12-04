// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';
import {fileURLToPath} from 'node:url';

const root = new URL('./fixtures/ple/', import.meta.url);
const manifest = JSON.parse(await readFile(new URL('manifest.json', root), 'utf8'));

async function checkedBytes(entry) {
  const bytes = await readFile(new URL(entry.path, root));
  assert.equal(createHash('sha256').update(bytes).digest('hex'), entry.sha256,
    `content differs from the pinned ${entry.path}`);
  return bytes;
}

// The upstream loops enumerate c, then b, then a in increasing order. Generate
// the same mathematical set independently by solving for a rather than running
// the Logo program to obtain its expected transcript.
function triplesThrough40() {
  const rows = [];
  for (let c = 1; c <= 40; c++) {
    for (let b = 1; b <= c; b++) {
      const a = Math.sqrt(c * c - b * b);
      if (Number.isInteger(a) && a >= 1 && a <= b) rows.push(`${a}, ${b}, ${c}`);
    }
  }
  assert.equal(rows.length, 16);
  return rows.join('\n') + '\n';
}

const output = {
  greeting: 'Hello, World!\n',
  'pythagorean-triples': triplesThrough40(),
};

export async function checkPleFixtures(t, execute) {
  await checkedBytes(manifest.license);
  for (const program of manifest.programs) {
    await t.test(`${program.path} (${program.expect})`, async () => {
      const bytes = await checkedBytes(program);
      const path = fileURLToPath(new URL(program.path, root));
      const actual = await execute(path, bytes);
      if (program.expect === 'dialect-exclusion') {
        assert.equal(actual.status, 1);
        assert.equal(actual.stdout, '');
        assert.equal(actual.stderr, `${actual.sourceLabel}:${program.line}: ${program.diagnostic}\n`);
      } else {
        assert.ok(Object.hasOwn(output, program.expect), `unknown oracle: ${program.expect}`);
        assert.equal(actual.status, 0, actual.stderr);
        assert.equal(actual.stderr, '');
        assert.equal(actual.stdout, output[program.expect]);
      }
    });
  }
}
