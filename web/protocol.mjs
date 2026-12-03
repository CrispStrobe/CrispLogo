// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
export const PROTOCOL = 1;
export const CONTROL_RESERVE = 2048;
export const DEFAULT_LIMITS = Object.freeze({
  sourceBytes: 65536, inputBytes: 16384, outputBytes: 65536,
  turtleEvents: 4096, maxMessages: 256, maxMessageBytes: 524288,
  batchEvents: 32, batchBytes: 8192, maxPolls: 1000000,
  maxElapsedMs: 10000, timeoutMs: 15000, initTimeoutMs: 15000,
});
const ranges = {
  sourceBytes: [1, 1048576], inputBytes: [0, 1048576], outputBytes: [1, 1048576],
  turtleEvents: [1, 50000], maxMessages: [3, 1024], maxMessageBytes: [4096, 8388608],
  batchEvents: [1, 256], batchBytes: [512, 16384], maxPolls: [0, 100000000],
  maxElapsedMs: [0, 60000], timeoutMs: [0, 120000], initTimeoutMs: [1, 120000],
};
export function normalizeLimits(options = {}) {
  if (!options || typeof options !== 'object' || Array.isArray(options)) throw new TypeError('Invalid limits');
  const result = {...DEFAULT_LIMITS};
  for (const [key, value] of Object.entries(options)) {
    const range = ranges[key];
    if (!range || !Number.isSafeInteger(value) || value < range[0] || value > range[1]) {
      throw new RangeError('Invalid ' + key + ' limit');
    }
    result[key] = value;
  }
  return Object.freeze(result);
}
const encoder = new TextEncoder();
export const byteLength = text => encoder.encode(text).byteLength;
export const wireBytes = message => byteLength(JSON.stringify(message));
export function validNativeId(id) {
  if (typeof id !== 'string' || !/^(0|[1-9]\d{0,9}):(0|[1-9]\d{0,9})$/.test(id)) return false;
  const [hi, lo] = id.split(':').map(Number);
  return hi <= 0xffffffff && lo <= 0xffffffff && (hi !== 0 || lo !== 0);
}
export function nextNativeId(id = '0:0') {
  const [hi, lo] = id.split(':').map(Number);
  if (lo < 0xffffffff) return hi + ':' + (lo + 1);
  if (hi < 0xffffffff) return (hi + 1) + ':0';
  throw new RangeError('Native run ID exhausted');
}
export function validTurtle(event) {
  if (!event || typeof event !== 'object') return false;
  const finite = (...keys) => keys.every(key => Number.isFinite(event[key]) && Math.abs(event[key]) <= 1e9);
  const colour = Number.isInteger(event.colour) && event.colour >= 0 && event.colour <= 0xffffff;
  if (event.type === 'clear' || event.type === 'background') return colour;
  if (event.type === 'line') return finite('x1', 'y1', 'x2', 'y2') && colour &&
    Number.isInteger(event.width) && event.width >= 1 && event.width <= 255 && event.pen === 1;
  if (event.type === 'turtle') return finite('x', 'y', 'heading') && typeof event.visible === 'boolean';
  return false;
}
