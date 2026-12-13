// Copyright 2026 CrispLogo contributors. SPDX-License-Identifier: MIT.
// Reproduce the independent REMAINDER arithmetic review without compiling Logo.
// Usage: node remainder-exact-bigint.mjs /path/to/compiler/js_runtime.mjs
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';

if (process.argv.length !== 3) throw new Error('Provide compiler/js_runtime.mjs');
const source = readFileSync(process.argv[2], 'utf8');
const runtime = vm.runInNewContext(source + '\nconst numericWords = new Map(); createRuntime({}, "review.lgo");');
const bytes = new ArrayBuffer(4), view = new DataView(bytes);
let state = 0x13dec202, tested = 0, invalid = 0, zero = 0;
const next = () => { state ^= state << 13; state ^= state >>> 17; state ^= state << 5; return state >>> 0; };
const asFloat = bits => { view.setUint32(0, bits); return view.getFloat32(0); };
const check = (a, b) => {
    if (!Number.isFinite(a) || !Number.isFinite(b)) { invalid++; return; }
    if (Math.trunc(b) === 0) { zero++; return; }
    const expected = Number(BigInt(Math.trunc(a)) % BigInt(Math.trunc(b)));
    const actual = runtime.remainder('ReMaInDeR', a, b);
    assert.ok(Object.is(actual, expected), `Mismatch ${a} % ${b}: ${actual} != ${expected}`);
    tested++;
};
for (let i = 0; i < 400000; i++) check(asFloat(next()), asFloat(next()));
const edge = [0, -0, 1, -1, Math.fround(0.99999994), Math.fround(1.99999988),
    Math.fround(1.00000012), Math.fround(1.17549435e-38), Math.fround(3.40282347e38),
    -Math.fround(3.40282347e38), 2147483648, -2147483648, 4294967296,
    9007199254740992, Math.fround(16777217)];
for (const a of edge) for (const b of edge) check(a, b);
console.log(JSON.stringify({seed: '0x13dec202', randomPairs: 400000,
    edgePairs: edge.length ** 2, finiteNonzeroDivisorPairsPassed: tested,
    nonfinitePairsSkipped: invalid, zeroTruncatedDivisorPairsSkipped: zero,
    oracle: 'Exact BigInt remainder after binary32 input truncation; Object.is result comparison includes zero sign.'}));
