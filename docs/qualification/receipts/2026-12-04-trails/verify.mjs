// SPDX-License-Identifier: MIT
// Usage: node verify.mjs path/to/pico-logo.wasm path/to/trails path/to/upstream-trails
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';

const [wasmFile, portFile, originalFile] = process.argv.slice(2);
const wasm = readFileSync(wasmFile);
const port = readFileSync(portFile, 'utf8');
const original = readFileSync(originalFile, 'utf8');
const sha256 = data => createHash('sha256').update(data).digest('hex');
assert.equal(sha256(wasm), '68e72cb839cbcf0db975e35092ede70007778549d4a87fb5ddb9481083f4b728');
assert.equal(sha256(port), 'c130b74f55182e122ad7db91454f2cce845c9670db76d7a6c28c40a9da752565');
const originalBytes = Buffer.from(original);
const originalBlob = createHash('sha1').update('blob ' + originalBytes.length + '\0').update(originalBytes).digest('hex');
assert.equal(originalBlob, 'cb63608707d18818806e759fb85e777c00c374e7');

let exports, stdout, stderr, result, random = 0;
const imports = {
  __assert_fail: (expr, file, line) => { throw new Error('native assertion at line ' + line); },
  emscripten_get_now: () => performance.now(),
  emscripten_resize_heap: () => false,
  fd_write: () => { throw new Error('unexpected untagged native output'); },
  js_begin: () => {},
  js_write: (lo, hi, error, ptr, size) => {
    const bytes = Buffer.from(exports.memory.buffer, ptr, size);
    (error ? stderr : stdout).push(Buffer.from(bytes));
    return true;
  },
  js_turtle: () => true,
  js_end: (lo, hi, status, pollsLo, pollsHi, bytes, events, limited, inputOverflow) => {
    result = {status, polls: pollsHi * 2 ** 32 + (pollsLo >>> 0), bytes, events, limited, inputOverflow};
  },
  random_u32: () => ++random,
};
const {instance} = await WebAssembly.instantiate(wasm, {env: imports, wasi_snapshot_preview1: imports});
exports = instance.exports;
exports.__wasm_call_ctors?.();
assert(exports.logo_wasm_create(1000000, 50000000, 60000, 1000000));

function allocate(text) {
  const bytes = Buffer.from(text);
  const ptr = exports.malloc(bytes.length + 1);
  assert(ptr);
  const heap = new Uint8Array(exports.memory.buffer);
  heap.set(bytes, ptr);
  heap[ptr + bytes.length] = 0;
  return [ptr, bytes.length];
}
function run(suffix, input = '') {
  stdout = []; stderr = []; result = undefined;
  const [a, n] = allocate(port + '\n' + suffix + '\n');
  const [b, m] = allocate(input);
  const status = exports.logo_wasm_eval(a, n, b, m);
  exports.free(a); exports.free(b);
  assert.equal(result.status, status);
  assert.equal(result.limited, 0);
  assert.equal(result.inputOverflow, 0);
  return {status, out: Buffer.concat(stdout).toString(), err: Buffer.concat(stderr).toString()};
}

const shapes = [];
let actors = 0, bonus = 0;
for (const line of original.split('\n')) {
  if (!/^(?:  putsh |make "tt\.shapes lput \[)/.test(line)) continue;
  const match = line.match(/\[([\d ]+)\]/);
  if (!match) continue;
  const name = line.startsWith('make') ? 'tt.shape.bonus.' + ++bonus : 'tt.shape.actor.' + ++actors;
  shapes.push({name, rows: match[1].split(' ').map(Number)});
}
assert.equal(actors, 12); assert.equal(bonus, 8);
const shapeRun = run(shapes.map(shape => 'print ' + shape.name).join('\n'));
assert.equal(shapeRun.status, 0);
const output = shapeRun.out.trimEnd().split('\n');
assert.equal(output.length, shapes.length);
let checked = 0;
for (const [i, shape] of shapes.entries()) {
  const words = output[i].split(' ');
  assert.equal(shape.rows.length, 16); assert.equal(words.length, 16);
  for (const [y, word] of words.entries()) {
    assert.equal(word.length, 32);
    for (let x = 0; x < 16; ++x) {
      const mask = 128 >> (x >> 1);
      assert.equal(word.slice(2 * x, 2 * x + 2), shape.rows[y] & mask ? 'fe' : 'ff', shape.name);
      ++checked;
    }
  }
}
assert.equal(checked, 5120);

const rules = run(`decode.map init.game print count :tt.tiles print count first :tt.tiles print count.paint
print next.col 1 18 2
print next.col 28 27 4
print tile.at 2 5
set.tile 2 5 1 print count.paint
add.score 10 print :tt.score print :tt.high
make "tt.quit "true print game.over?`);
assert.deepEqual(rules, {status: 0, out: '36\n28\n236\n28\n1\n2\n235\n10\n10\ntrue\n', err: ''});
const entry = run('trails', 'Q');
assert.equal(entry.status, 1);
assert.match(entry.err, /I can't run setpalette on this device in setup\.palette/);
console.log(JSON.stringify({shapes: shapes.length, pixels: checked, rules: rules.out, entry: entry.err}));
