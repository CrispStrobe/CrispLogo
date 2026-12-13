// Copyright 2026 CrispLogo contributors. SPDX-License-Identifier: MIT.
// Reproduce the independent REMAINDER runtime error and position review.
// Usage: node remainder-errors.mjs /path/to/compiler/js_runtime.mjs
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';

if (process.argv.length !== 3) throw new Error('Provide compiler/js_runtime.mjs');
const source = readFileSync(process.argv[2], 'utf8');
const create = vm.runInNewContext(source + '\nconst numericWords = new Map(); createRuntime;');
const cases = [
    [Infinity, 0, "ReMaInDeR doesn't like inf as input"],
    [-Infinity, 'bad', "ReMaInDeR doesn't like -inf as input"],
    [NaN, 0, "ReMaInDeR doesn't like nan as input"],
    [2, Infinity, "ReMaInDeR doesn't like inf as input"],
    [2, NaN, "ReMaInDeR doesn't like nan as input"],
    ['first', 'second', "ReMaInDeR doesn't like first as input"],
    ['first', 0, "ReMaInDeR doesn't like first as input"],
    [3, -0.75, "Can't divide by zero"],
    [3, -0, "Can't divide by zero"],
];
for (const [a, b, message] of cases) {
    const diagnostics = [];
    const r = create({diagnostic: d => diagnostics.push(d)}, 'review.lgo');
    const frame = r.frame(r.root, 'probe', [], []);
    r.at(frame, 12, 9);
    assert.equal(r.execute(() => r.remainder('ReMaInDeR', a, b)), 1);
    assert.equal(JSON.stringify(diagnostics), JSON.stringify([{file: 'review.lgo',
        line: 12, column: 9, message: message + ' in probe'}]));
}
console.log(JSON.stringify({runtimeErrorProbesPassed: cases.length,
    checks: 'nonfinite numeric operands; left-to-right error precedence; zero truncation; source location and procedure suffix'}));
