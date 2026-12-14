// Copyright 2026 CrispLogo contributors. MIT; see LICENSE.
import assert from 'node:assert/strict';

// Reuse the seven native startup vectors and their documented tolerances.
// These circle equations compute each ideal vertex directly; they do not
// reproduce arc.walk's binary32 chord calculation or accumulated movement.
export const startupDrawings = [
  {command: 'arcr 12 90', radius: 12, sweep: 90, pieces: 12},
  {command: 'arcl 12 90', radius: 12, sweep: -90, pieces: 12},
  {command: 'arcr 12 -90', radius: 12, sweep: -90, pieces: 12},
  {command: 'arcl 12 -90', radius: 12, sweep: 90, pieces: 12},
  {command: 'circler 12', radius: 12, sweep: 360, pieces: 46},
  {command: 'circlel 12', radius: 12, sweep: -360, pieces: 46},
  {command: 'arc.walk 12 0', radius: 12, sweep: 0, pieces: 0},
  {command: 'pu arcr 12 90 pd fd 4', radius: 12, sweep: 90, pieces: 12, penUp: true},
  {command: 'arcr 12.5 31.25', radius: 12.5, sweep: 31.25, pieces: 4},
  {command: 'pu ht setpos [5 -7] rt 37 arc.walk 12 0', radius: 12, sweep: 0, pieces: 0,
    final: [5, -7, 37], penDown: false, visible: false},
];
export const startupCoordinateTolerance = 0.0002;
export const startupHeadingTolerance = 0.001;
export const startupInvocation = '\n' + startupDrawings.map(({command}) =>
  `cs setbg 0 pd st window\n${command}\nwrap\n`).join('');

export function startupVertex({radius, sweep, pieces}, index) {
  if (!pieces) return [0, 0];
  const angle = Math.abs(sweep) * index / pieces * Math.PI / 180;
  return [Math.sign(sweep) * radius * (1 - Math.cos(angle)), radius * Math.sin(angle)];
}

export function splitStartupDrawings(events) {
  const groups = [];
  let group;
  for (const event of events) {
    if (event.kind === 'clear') {
      assert.equal(group, undefined, 'drawing must finish before the next clear');
      group = [];
    }
    assert.ok(group, 'every drawing starts with CLEARSCREEN');
    group.push(event);
    if (event.kind === 'wrap') { groups.push(group); group = undefined; }
  }
  assert.equal(group, undefined, 'each drawing records its final pose with WRAP');
  assert.equal(groups.length, startupDrawings.length);
  return groups;
}

export function assertStartupGeometry(events) {
  const groups = splitStartupDrawings(events);
  let maximumDelta = 0;
  function close(actual, expected, tolerance = startupCoordinateTolerance) {
    const delta = Math.abs(actual - expected);
    assert.ok(Number.isFinite(actual) && delta <= tolerance,
      `${actual} differs from independently expected ${expected} by ${delta}`);
    if (tolerance === startupCoordinateTolerance) maximumDelta = Math.max(maximumDelta, delta);
  }
  function point(event, expected, end = true) {
    close(event[end ? 'x2' : 'x1'], expected[0]);
    close(event[end ? 'y2' : 'y1'], expected[1]);
  }
  function heading(actual, expected) {
    close(((actual - expected) % 360 + 540) % 360 - 180, 0, startupHeadingTolerance);
  }
  groups.forEach((group, i) => {
    const vector = startupDrawings[i], lines = group.filter(e => e.kind === 'line');
    assert.equal(lines.length, vector.penUp ? 1 : vector.pieces, vector.command);
    if (vector.penUp) {
      point(lines[0], [12, 12], false);
      point(lines[0], [16, 12]);
      // Each pen-up chord still moves the turtle, with two surrounding turns.
      const poses = group.filter(e => e.kind === 'pose' && !e.pen_down);
      assert.equal(poses.length, vector.pieces * 3);
      for (let step = 0; step < vector.pieces; step++) {
        point(poses[3 * step], startupVertex(vector, step));
        point(poses[3 * step + 1], startupVertex(vector, step + 1));
        point(poses[3 * step + 2], startupVertex(vector, step + 1));
      }
    } else {
      lines.forEach((line, step) => {
        point(line, startupVertex(vector, step), false);
        point(line, startupVertex(vector, step + 1));
        heading(line.heading, vector.sweep * (step + 0.5) / vector.pieces);
        assert.deepEqual([line.pen_down, line.pen_colour, line.bg_colour], [true, 254, 0]);
      });
    }
    const final = vector.final || (vector.penUp ? [16, 12, 90] :
      [...startupVertex(vector, vector.pieces), vector.sweep]);
    const pose = group.at(-1);
    point(pose, final);
    heading(pose.heading, final[2]);
    assert.deepEqual([pose.pen_down, pose.visible, pose.pen_colour, pose.bg_colour],
      [vector.penDown ?? true, vector.visible ?? true, 254, 0]);
  });
  return maximumDelta;
}

export function assertStartupTrace(events, reference) {
  assert.equal(events.length, reference.length);
  let maximumDelta = 0;
  for (let i = 0; i < reference.length; i++) {
    const expected = {...reference[i]};
    for (const field of ['x1', 'y1', 'x2', 'y2', 'heading']) {
      const delta = Math.abs(events[i][field] - Math.fround(expected[field]));
      const tolerance = field === 'heading' ? startupHeadingTolerance : startupCoordinateTolerance;
      assert.ok(Number.isFinite(events[i][field]) && delta <= tolerance,
        `startup event ${i} ${field}: ${delta} > ${tolerance}`);
      maximumDelta = Math.max(maximumDelta, delta);
      expected[field] = events[i][field];
    }
    assert.deepEqual(events[i], expected, `startup event ${i}`);
  }
  return maximumDelta;
}
