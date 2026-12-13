// Copyright 2026 CrispLogo contributors. MIT; see LICENSE.
import assert from 'node:assert/strict';

// C99's trace host writes nine significant digits per float. Recover the
// binary32 values and allow the Stars oracle's tolerance for trig rounding.
export function assertTurtleTrace(events, reference) {
  assert.equal(events.length, reference.length);
  let maxDelta = 0;
  for (const [i, event] of events.entries()) {
    const expected = {...reference[i]};
    for (const field of ['x1', 'y1', 'x2', 'y2']) {
      const delta = Math.abs(event[field] - Math.fround(expected[field]));
      assert.ok(Number.isFinite(event[field]) && delta <= 0.0001,
        `event ${i} ${field}: ${event[field]} differs from ${expected[field]}`);
      maxDelta = Math.max(maxDelta, delta);
      expected[field] = event[field];
    }
    assert.deepEqual(event, expected, `event ${i}`);
  }
  return maxDelta;
}
