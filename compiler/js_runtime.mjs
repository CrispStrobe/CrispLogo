// Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
// Embedded in the static ES module. Each run owns its frames and turtle.
const f32 = Math.fround;
const emptyLocal = Symbol("empty Logo local");
const unboundGlobal = Symbol("unassigned Logo global");

// Follow core/format_number_impl.h, including its per-step binary32 rounding
// and choice of scientific notation before rounding the significand.
function formatLogoNumber(n) {
    if (Number.isNaN(n)) return "nan";
    const sign = n < 0 ? "-" : "";
    let scaled = Math.abs(n);
    if (scaled > f32(3.4e38)) return sign + "inf";
    if (scaled === 0) return "0";
    let exponent = 0;
    if (scaled >= 10) {
        for (const step of [32, 16, 8, 4, 1]) {
            while (scaled >= f32(10 ** step)) {
                scaled = f32(scaled * f32(10 ** -step));
                exponent += step;
            }
        }
    } else if (scaled < 1) {
        for (const step of [32, 16, 8, 4, 1]) {
            while (scaled < f32(10 ** (1 - step))) {
                scaled = f32(scaled * f32(10 ** step));
                exponent -= step;
            }
        }
    }
    const scientific = exponent < -4 || exponent > 5;
    scaled = f32(scaled + f32(0.0000005));
    if (scaled >= 10) {
        scaled = f32(scaled * f32(0.1));
        exponent++;
    }
    let digits = "";
    for (let i = 0; i < 6 && scaled > f32(0.000001); i++) {
        const digit = Math.min(9, Math.trunc(scaled));
        digits += String(digit);
        scaled = f32(f32(scaled - digit) * 10);
    }
    digits = digits.replace(/0+$/, "");
    if (scientific) {
        const mantissa = digits.length > 1 ? digits[0] + "." + digits.slice(1) : digits;
        return sign + mantissa + (exponent < 0 ? "n" : "e") + Math.abs(exponent);
    }
    if (exponent < 0) return sign + "0." + "0".repeat(-exponent - 1) + digits;
    const before = exponent + 1;
    if (digits.length <= before) return sign + digits.padEnd(before, "0");
    return sign + digits.slice(0, before) + "." + digits.slice(before);
}

// Convert an unsigned decimal directly to binary32. Going through Number
// first can round a value onto a binary32 midpoint from either side.
function decimalFloat(digits, scale) {
    digits = digits.replace(/^0+/, "");
    if (!digits || digits.length + scale < -45) return 0;
    if (digits.length + scale > 39) return Infinity;
    let numerator = BigInt(digits), denominator = 1n;
    if (scale >= 0) numerator *= 10n ** BigInt(scale);
    else denominator = 10n ** BigInt(-scale);

    // Locate the leading binary digit, then round to 24 significant bits.
    // Subnormals keep the fixed spacing 2^-149.
    let exponent = numerator.toString(2).length - denominator.toString(2).length;
    const below = exponent >= 0 ? numerator < (denominator << BigInt(exponent)) :
                  (numerator << BigInt(-exponent)) < denominator;
    if (below) --exponent;
    const unit = Math.max(exponent - 23, -149);
    if (unit >= 0) denominator <<= BigInt(unit);
    else numerator <<= BigInt(-unit);
    let significand = numerator / denominator;
    const twiceRemainder = 2n * (numerator % denominator);
    if (twiceRemainder > denominator || (twiceRemainder === denominator && significand % 2n === 1n))
        ++significand;
    return f32(Number(significand) * 2 ** unit);
}

function asLogoNumber(value) {
    if (typeof value === "number") return value;
    if (typeof value !== "string") return undefined;
    const literal = numericWords.get(value);
    if (literal !== undefined) return literal;
    const match = /^([+-]?)(\d*)(?:\.(\d*))?(?:[eE]([+-]?\d+)|[nN](\d+))?$/.exec(value);
    if (!match) return undefined;
    const [, sign, whole, fraction = "", exponent = "0", negativePlaces = "0"] = match;
    if (!whole && !fraction) return undefined;
    let number = decimalFloat(whole + fraction, Number(exponent) - fraction.length);
    if (sign === "-") number = -number;
    // core/n_number_impl.h rounds the mantissa and each division separately.
    const places = Math.min(84, Number(negativePlaces));
    for (let i = 0; i < places && number !== 0; ++i) number = f32(number / 10);
    return number;
}

// PRINT omits the outer brackets and preserves every item. Diagnostics
// retain brackets and use the same 128-byte display buffer as the native
// interpreter. The shared frontend admits printable ASCII list atoms.
function printList(items) {
    return items.map(item => Array.isArray(item) ? "[" + printList(item) + "]" : item).join(" ");
}

function describeList(items) {
    let result = "";
    function append(list) {
        if (result.length === 127) return;
        result += "[";
        for (let i = 0; i < list.length && result.length < 126; i++) {
            if (i) result += " ";
            if (Array.isArray(list[i])) append(list[i]);
            else result += list[i].slice(0, 126 - result.length);
        }
        if (result.length < 127) result += "]";
    }
    append(items);
    return result;
}

function logoText(value) {
    if (typeof value === "number") return formatLogoNumber(value);
    if (Array.isArray(value)) return describeList(value);
    return value === emptyLocal ? "" : value;
}

// The Pico dialect folds only ASCII letters, including in external input.
function foldLogoWord(word) {
    return word.replace(/[A-Z]/g, letter => letter.toLowerCase());
}

function equalLogoValues(left, right) {
    if (Array.isArray(left) && Array.isArray(right)) {
        return left.length === right.length &&
               left.every((item, index) => equalLogoValues(item, right[index]));
    }
    if (typeof left === "string" && typeof right === "string")
        return foldLogoWord(left) === foldLogoWord(right);
    if (typeof left !== "number" && typeof right !== "number") return false;
    return asLogoNumber(left) === asLogoNumber(right);
}

function createRuntime(host, file) {
    const root = {parent: null, name: null, cells: new Map(), depth: 0};
    let current = root, line = 1, column = 1;
    let x = 0, y = 0, heading = 0, penDown = true, visible = true, wrap = false;
    const {width, height} = host.viewport ?? {};
    const hasViewport = Number.isInteger(width) && width > 0 && width <= 65535 &&
                        Number.isInteger(height) && height > 0 && height <= 65535;
    let penColour = 254, bgColour = 255;
    let seeded = false, randomState = 0n;
    const failure = Symbol("Logo failure"), stopped = Symbol("Logo stopped");

    function fail(message) {
        if (current.name) message += " in " + current.name;
        host.diagnostic?.({file, line, column, message});
        throw failure;
    }

    function stop() {
        host.diagnostic?.({file, line, column, message: "Stopped!"});
        throw stopped;
    }

    function poll() {
        if (host.cancelled?.()) stop();
    }

    let stagedCalls = 0;
    const listShapes = new WeakMap();
    const maxListCells = 65535;
    const maxListDepth = 64;

    // Count each occurrence of a shared sublist so both PRINT and structural
    // equality stay bounded. Immutable arrays let us reuse their measurements.
    function listShape(items) {
        const cached = listShapes.get(items);
        if (cached) return cached;
        let cells = items.length, depth = 1;
        for (const item of items) {
            if (!Array.isArray(item)) continue;
            const child = listShape(item);
            cells += child.cells;
            depth = Math.max(depth, child.depth + 1);
        }
        if (depth > maxListDepth) fail("Compiled list nesting limit exceeded");
        if (cells > maxListCells) fail("Out of space");
        const shape = {cells, depth};
        listShapes.set(items, shape);
        return shape;
    }

    function buildList(sentence, ...values) {
        const items = [];
        for (const value of values) {
            if (value === emptyLocal) continue;
            if (sentence && Array.isArray(value)) {
                if (items.length + value.length > maxListCells) fail("Out of space");
                for (const item of value) items.push(item);
            } else {
                items.push(typeof value === "number" ? formatLogoNumber(value) : value);
            }
        }
        listShape(items);
        return Object.freeze(items);
    }

    function numeric(value, spelling) {
        const n = asLogoNumber(value);
        if (n !== undefined) return n;
        if (!spelling) fail("I don't know what to do with " + logoText(value));
        fail(spelling + " doesn't like " + logoText(value) + " as input");
    }

    // Fixed-stream PCG32 XSH-RR, translated from third_party/pcg/pcg32_impl.h.
    // Copyright 2014-2019 Melissa O'Neill and the PCG Project contributors.
    // The complete MIT notice is embedded alongside this runtime.
    function randomDraw() {
        const previous = randomState;
        randomState = BigInt.asUintN(64,
            previous * 6364136223846793005n + 1442695040888963407n);
        const shifted = Number(BigInt.asUintN(32, ((previous >> 18n) ^ previous) >> 27n));
        const rotate = Number(previous >> 59n);
        return ((shifted >>> rotate) | (shifted << ((-rotate) & 31))) >>> 0;
    }

    function item(spelling, position, object) {
        const n = numeric(position, spelling);
        if (!(n >= 1 && n < 2147483648))
            fail(spelling + " doesn't like " + logoText(position) + " as input");
        const offset = Math.trunc(n) - 1;
        if (Array.isArray(object)) {
            if (offset >= object.length) fail("Too few items in []");
            return object[offset];
        }
        if (typeof object !== "string" && typeof object !== "number")
            fail(spelling + " doesn't like " + logoText(object) + " as input");
        const word = logoText(object);
        if (offset >= word.length) fail("Too few items in " + word);
        return word[offset];
    }

    function member(spelling, needle, group) {
        if (Array.isArray(group)) return group.some(item => equalLogoValues(needle, item));
        if (typeof group !== "string" && typeof group !== "number")
            fail(spelling + " doesn't like " + logoText(group) + " as input");
        if (typeof needle !== "string" && typeof needle !== "number") return false;
        const part = logoText(needle);
        return part.length > 0 && foldLogoWord(logoText(group)).includes(foldLogoWord(part));
    }

    function truth(spelling, value) {
        if (typeof value === "string") {
            if (/^true$/i.test(value)) return true;
            if (/^false$/i.test(value)) return false;
        }
        fail(spelling + " is not true or false");
    }

    function declare(frame, name) {
        if (frame !== root && ++frame.declarations > 128) fail("Local declaration limit exceeded");
        if (frame.cells.has(name)) return;
        if (frame === root && frame.cells.size >= 254) fail("Out of space");
        frame.cells.set(name, frame === root ? unboundGlobal : emptyLocal);
    }

    function owner(frame, name) {
        while (frame && !frame.cells.has(name)) frame = frame.parent;
        return frame;
    }

    function turtleEvent(kind, x2 = x, y2 = y) {
        if (host.turtle({kind, x1: x, y1: y, x2, y2, heading, pen_down: penDown,
                         visible, pen_colour: penColour, bg_colour: bgColour}) === false) {
            fail("Turtle host rejected event");
        }
    }

    // Screen coordinates grow right and down from an integer pixel origin.
    // Reduce first so a large binary32 coordinate cannot swallow the origin.
    function foldAxis(coordinate, span) {
        let folded = coordinate % span;
        const minimum = -Math.floor(span / 2);
        if (folded < minimum) folded = f32(folded + span);
        if (folded >= minimum + span) folded = f32(folded - span);
        return folded === 0 ? 0 : folded;
    }

    function position(nextX, nextY) {
        if (wrap && !hasViewport) fail("WRAP movement requires a turtle viewport");
        if (!(Math.abs(nextX) <= 1e9 && Math.abs(nextY) <= 1e9)) fail("Turtle out of bounds");
        // The host needs the entire stroke to draw every crossing.
        if (penDown) turtleEvent("line", nextX, nextY);
        x = wrap ? foldAxis(nextX, width) : nextX;
        y = wrap ? -foldAxis(-nextY, height) : nextY;
        turtleEvent("pose");
    }

    return {
        root,
        poll,
        ceildiv(numerator, denominator) {
            const n = numeric(numerator, "clceildiv"), d = numeric(denominator, "clceildiv");
            if (!Number.isInteger(n) || n < 0 || n > 32767 ||
                !Number.isInteger(d) || d < 1 || d > 32767) return -1;
            return Math.ceil(n / d);
        },
        bcdDecode(value) {
            const byte = numeric(value, "clbcddecode");
            if (!Number.isInteger(byte) || byte < 0 || byte > 255) return -1;
            const tens = byte >> 4, ones = byte & 15;
            return tens <= 9 && ones <= 9 ? 10 * tens + ones : -1;
        },
        integer(spelling, value) {
            return Math.trunc(numeric(value, spelling));
        },
        absolute(spelling, value) {
            // numeric() already converts words to binary32; ABS only clears the sign.
            return Math.abs(numeric(value, spelling));
        },
        sine(spelling, value) {
            // Match the native float constant and multiplication before sinf.
            const radians = f32(numeric(value, spelling) * f32(f32(Math.PI) / 180));
            return f32(Math.sin(radians));
        },
        remainder(spelling, dividend, divisor) {
            // Validate both binary32 operands in authored order, as C99 does.
            // Truncation does not narrow to a host integer width.
            const n = numeric(dividend, spelling);
            if (!Number.isFinite(n)) fail(spelling + " doesn't like " + logoText(dividend) + " as input");
            const d = numeric(divisor, spelling);
            if (!Number.isFinite(d)) fail(spelling + " doesn't like " + logoText(divisor) + " as input");
            const truncated = Math.trunc(d);
            if (truncated === 0) fail("Can't divide by zero");
            const result = f32(Math.trunc(n) % truncated);
            return result === 0 ? 0 : result;
        },
        rerandom(spelling, value) {
            const n = numeric(value, spelling);
            if (!Number.isFinite(n)) fail(spelling + " doesn't like " + logoText(value) + " as input");
            const seed = Math.trunc(n % 4294967296) >>> 0;
            randomState = 0n;
            randomDraw();
            randomState += BigInt(seed);
            randomDraw();
            seeded = true;
        },
        random(spelling, value) {
            const n = numeric(value, spelling);
            if (!Number.isFinite(n) || n < 1 || n > 2147483647)
                fail(spelling + " doesn't like " + logoText(value) + " as input");
            let draw;
            if (seeded) draw = randomDraw();
            else {
                if (typeof host.randomU32 !== "function") fail("Random host unavailable");
                try { draw = host.randomU32(); }
                catch { fail("Random host rejected draw"); }
                if (!Number.isInteger(draw) || draw < 0 || draw > 4294967295)
                    fail("Random host rejected draw");
            }
            // Match C99's modulo draw, then its conversion back to Logo binary32.
            return f32(draw % Math.trunc(n));
        },
        execute(body) {
            try {
                body();
                return 0;
            } catch (error) {
                if (error === failure) return 1;
                if (error === stopped) return 2;
                throw error;
            }
        },
        at(frame, sourceLine, sourceColumn) {
            current = frame;
            line = sourceLine;
            column = sourceColumn;
        },
        frame(parent, name, parameterNames, values) {
            if (parent.depth >= 32) fail("Too many nested operations");
            const cells = new Map();
            for (let i = 0; i < parameterNames.length; i++) cells.set(parameterNames[i], values[i]);
            return {parent, name, cells, depth: parent.depth + 1, declarations: parameterNames.length};
        },
        get(frame, name) {
            const binding = owner(frame, name);
            if (!binding || binding.cells.get(name) === unboundGlobal) fail(name + " has no value");
            return binding.cells.get(name);
        },
        make(frame, name, value) {
            const binding = owner(frame, name);
            if (!binding) declare(root, name);
            (binding || root).cells.set(name, value);
        },
        local: declare,
        localmake(frame, name, value) {
            declare(frame, name);
            frame.cells.set(name, value);
        },
        value(result, procedure) {
            if (result === undefined) fail(procedure + " didn't output");
            return result;
        },
        unused(result) {
            if (result !== undefined) fail("I don't know what to do with " + logoText(result));
        },
        buildList,
        beginStagedInputs(limit) {
            if (stagedCalls >= limit) fail("Too many nested operations");
            ++stagedCalls;
        },
        endStagedInputs() { --stagedCalls; },
        readWord() {
            let word = "";
            poll();
            for (;;) {
                const byte = host.readByte ? host.readByte() : -1;
                poll();
                if (byte === -3) stop();
                if (byte === -1 && !word.length) return Object.freeze([]);
                if (byte === -1 || byte === 10)
                    return word.endsWith("\r") ? word.slice(0, -1) : word;
                if (!Number.isInteger(byte) || byte < 0 || byte > 255) fail("Input failed");
                if (byte === 0) fail("READWORD input contains a NUL byte");
                // Reserve a 256th byte only for the CR of a line ending.
                if (word.length > 255 || (word.length === 255 && byte !== 13))
                    fail("READWORD input exceeds 255 bytes");
                word += String.fromCharCode(byte);
            }
        },
        print(value) {
            const text = Array.isArray(value) ? printList(value) : logoText(value);
            if (!host.write || host.write(text + "\n") === false) fail("Output failed");
        },
        truth,
        inspect(op, spelling, value, object) {
            const word = typeof value === "string" || typeof value === "number";
            const list = Array.isArray(value);
            switch (op) {
            case "item": return item(spelling, value, object);
            case "first": return item(spelling, 1, value);
            case "butfirst":
                if (word && logoText(value).length) return logoText(value).slice(1);
                // Drop the old head, retaining immutable nested values. Measure
                // the new tail's shape separately from the original list.
                if (list && value.length) return Object.freeze(value.slice(1));
                break;
            case "reverse":
                // Words contain Logo bytes; nested lists remain immutable.
                if (word) return logoText(value).split("").reverse().join("");
                if (list) return Object.freeze([...value].reverse());
                break;
            case "fput":
                // Match the interpreter's container-first validation. The
                // singleton prefix preserves an element that is itself a list.
                if (!Array.isArray(object))
                    fail(spelling + " doesn't like " + logoText(object) + " as input");
                if (word || list)
                    return buildList(true, [word ? logoText(value) : value], object);
                break;
            case "not": return String(!truth(spelling, value));
            case "member?": return String(member(spelling, value, object));
            case "before?":
                if (!word) break;
                if (typeof object !== "string" && typeof object !== "number")
                    fail(spelling + " doesn't like " + logoText(object) + " as input");
                return String(logoText(value) < logoText(object));
            case "lowercase":
                if (word) return foldLogoWord(logoText(value));
                break;
            case "word?": return String(word);
            case "list?": return String(list);
            case "number?": return String(asLogoNumber(value) !== undefined);
            case "empty?":
                if (typeof value === "number") return "false";
                if (word || list) return String(value.length === 0);
                break;
            case "count":
                if (list) return value.length;
                if (word) return logoText(value).length;
                break;
            default: throw new Error("Unknown compiled Logo reporter " + op);
            }
            fail(spelling + " doesn't like " + logoText(value) + " as input");
        },
        repcount(value) {
            if (value === 0) fail("REPCOUNT outside compiled integer range");
            return f32(value);
        },
        count(value) {
            const n = numeric(value, "repeat");
            if (!Number.isFinite(n) || n > 2147483647 || n < -2147483648)
                fail("REPEAT count outside compiled integer range");
            return Math.trunc(n);
        },
        math(op, spelling, left, right) {
            if (op === "=" || op === "!") {
                const equal = equalLogoValues(left, right);
                return String(op === "=" ? equal : !equal);
            }
            const operatorName = spelling || op;
            const a = numeric(left, op === "~" ? null : operatorName);
            if (op === "~") return -a;
            const b = numeric(right, operatorName);
            switch (op) {
            case "+": return f32((spelling === "sum" ? 0 + a : a) + b);
            case "-": return f32(a - b);
            case "*": return f32(a * b);
            case "/":
                if (b === 0) fail("Can't divide by zero");
                return f32(a / b);
            case "<": return String(a < b);
            case ">": return String(a > b);
            default: throw new Error("Unknown compiled Logo operator " + op);
            }
        },
        turtle(op, spelling, value) {
            if (op === "setpos") {
                if (!Array.isArray(value))
                    fail(spelling + " doesn't like " + logoText(value) + " as input");
                const coordinates = [];
                // Consume each coordinate in order, ignoring any list tail.
                for (let i = 0; i < 2; i++) {
                    if (i === value.length) fail("Too few items in " + logoText(value));
                    const coordinate = asLogoNumber(value[i]);
                    if (coordinate === undefined)
                        fail(spelling + " doesn't like " + logoText(value) + " as input");
                    coordinates.push(coordinate);
                }
                if (!host.turtle) fail("Turtle host unavailable");
                position(coordinates[0], coordinates[1]);
                return;
            }
            const angleOrDistance = value === undefined ? 0 : numeric(value, spelling);
            const background = op === "setbackground";
            if (background || op === "setpencolor") {
                // Match C99's defined range before truncating and narrowing.
                const n = angleOrDistance;
                if (!Number.isFinite(n) || (background ? n < 0 || n > 254 : n <= -1 || n >= 65536))
                    fail(spelling + " doesn't like " + logoText(value) + " as input");
                if (!host.turtle) fail("Turtle host unavailable");
                const index = Math.trunc(n) & 255;
                if (background) bgColour = index;
                else penColour = index;
                turtleEvent(background ? "background" : "pen");
                return;
            }
            if (!host.turtle) fail("Turtle host unavailable");
            switch (op) {
            case "penup": case "pendown":
                penDown = op === "pendown";
                break;
            case "hideturtle": case "showturtle":
                visible = op === "showturtle";
                turtleEvent("pose");
                break;
            case "clearscreen":
                turtleEvent("clear");
                x = y = 0;
                turtleEvent("pose");
                heading = 0;
                turtleEvent("pose");
                break;
            case "window":
                wrap = false;
                turtleEvent(op);
                break;
            case "wrap": {
                let homed = false;
                if (!wrap && hasViewport) {
                    const left = -Math.floor(width / 2), top = Math.floor(height / 2);
                    if (x < left || x >= left + width || y > top || y <= top - height) {
                        x = y = heading = 0;
                        homed = true;
                    }
                }
                wrap = true;
                turtleEvent(op);
                if (homed) turtleEvent("pose");
                break;
            }
            case "fullscreen":
                turtleEvent(op);
                break;
            case "right": case "left":
                heading = f32(heading + (op === "right" ? angleOrDistance : -angleOrDistance));
                turtleEvent("pose");
                break;
            case "forward": case "back": {
                const distance = op === "forward" ? angleOrDistance : -angleOrDistance;
                const radians = f32((heading % 360) * f32(f32(Math.PI) / 180));
                const nextX = f32(x + f32(f32(Math.sin(radians)) * distance));
                const nextY = f32(y + f32(f32(Math.cos(radians)) * distance));
                position(nextX, nextY);
                break;
            }
            default: throw new Error("Unknown compiled Logo turtle command " + op);
            }
        }
    };
}
