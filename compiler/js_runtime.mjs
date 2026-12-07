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

// Source words use the interpreter's exact conversion, even at binary32
// rounding boundaries. The only new numeric spellings at run time are ITEM
// digits and the at-most-six significant digits written by formatLogoNumber.
function asLogoNumber(value) {
    if (typeof value === "number") return value;
    if (typeof value !== "string") return undefined;
    const literal = numericWords.get(value);
    if (literal !== undefined) return literal;
    if (!/^-?\d+(?:\.\d+)?(?:[en]\d+)?$/.test(value)) return undefined;
    const marker = value.indexOf("n");
    if (marker < 0) return f32(Number(value));
    // Logo's N notation rounds the mantissa and each division separately.
    let number = f32(Number(value.slice(0, marker)));
    const places = Number(value.slice(marker + 1));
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

function equalLogoValues(left, right) {
    if (Array.isArray(left) && Array.isArray(right)) {
        return left.length === right.length &&
               left.every((item, index) => equalLogoValues(item, right[index]));
    }
    if (typeof left === "string" && typeof right === "string") {
        // Only ASCII letters fold in the Pico dialect.
        const fold = word => word.replace(/[A-Z]/g, letter => letter.toLowerCase());
        return fold(left) === fold(right);
    }
    if (typeof left !== "number" && typeof right !== "number") return false;
    return asLogoNumber(left) === asLogoNumber(right);
}

function createRuntime(host, file) {
    const root = {parent: null, name: null, cells: new Map(), depth: 0};
    let current = root, line = 1, column = 1;
    let x = 0, y = 0, heading = 0, penDown = true, visible = true;
    const failure = Symbol("Logo failure"), stopped = Symbol("Logo stopped");

    function fail(message) {
        if (current.name) message += " in " + current.name;
        host.diagnostic?.({file, line, column, message});
        throw failure;
    }

    function poll() {
        if (host.cancelled?.()) {
            host.diagnostic?.({file, line, column, message: "Stopped!"});
            throw stopped;
        }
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
                         visible, pen_colour: 254, bg_colour: 255}) === false) {
            fail("Turtle host rejected event");
        }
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
        print(value) {
            const text = Array.isArray(value) ? printList(value) : logoText(value);
            if (!host.write || host.write(text + "\n") === false) fail("Output failed");
        },
        truth(spelling, value) {
            if (typeof value === "string") {
                if (/^true$/i.test(value)) return true;
                if (/^false$/i.test(value)) return false;
            }
            fail(spelling + " is not true or false");
        },
        inspect(op, spelling, value, object) {
            const word = typeof value === "string" || typeof value === "number";
            const list = Array.isArray(value);
            switch (op) {
            case "item": return item(spelling, value, object);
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
            // An unassigned procedure local has neither a length nor contents.
            fail(spelling + " doesn't like  as input");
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
            const angleOrDistance = value === undefined ? 0 : numeric(value, spelling);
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
            case "right": case "left":
                heading = f32(heading + (op === "right" ? angleOrDistance : -angleOrDistance));
                turtleEvent("pose");
                break;
            case "forward": case "back": {
                const distance = op === "forward" ? angleOrDistance : -angleOrDistance;
                const radians = f32((heading % 360) * f32(f32(Math.PI) / 180));
                const nextX = f32(x + f32(f32(Math.sin(radians)) * distance));
                const nextY = f32(y + f32(f32(Math.cos(radians)) * distance));
                if (!(Math.abs(nextX) <= 1e9 && Math.abs(nextY) <= 1e9)) fail("Turtle out of bounds");
                if (penDown) turtleEvent("line", nextX, nextY);
                x = nextX;
                y = nextY;
                turtleEvent("pose");
                break;
            }
            default: throw new Error("Unknown compiled Logo turtle command " + op);
            }
        }
    };
}
