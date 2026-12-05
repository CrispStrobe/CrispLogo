// Copyright 2026 Pico Logo fork contributors. See LICENSE (MIT).
// Embedded unchanged in the standalone ES module emitted by logoc.
const f32 = Math.fround;

// The operations and binary32 constants follow core/format_number_impl.h
// (Copyright 2026 Blair Leduc, MIT). JavaScript's native decimal formatter
// uses different rounding, exponent spelling and fixed-point thresholds.
const scalesDown = [32, 16, 8, 4, 1].map(exponent =>
    [f32(10 ** exponent), f32(10 ** -exponent), exponent]);
const scalesUp = [32, 16, 8, 4, 1].map(exponent =>
    [f32(10 ** (1 - exponent)), f32(10 ** exponent), exponent]);

function formatNumber(number) {
    if (Number.isNaN(number)) return "nan";
    const sign = number < 0 ? "-" : "";
    let scaled = Math.abs(number);
    if (scaled > f32(3.4e38)) return sign + "inf";
    if (scaled === 0) return "0";

    let exponent = 0;
    if (scaled >= 10) {
        for (const [threshold, multiplier, places] of scalesDown) {
            while (scaled >= threshold) {
                scaled = f32(scaled * multiplier);
                exponent += places;
            }
        }
    } else if (scaled < 1) {
        for (const [threshold, multiplier, places] of scalesUp) {
            while (scaled < threshold) {
                scaled = f32(scaled * multiplier);
                exponent -= places;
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
        digits += digit;
        scaled = f32(f32(scaled - digit) * 10);
    }
    digits = digits.replace(/0+$/, "");
    if (scientific) {
        const tail = digits.length > 1 ? "." + digits.slice(1) : "";
        return sign + digits[0] + tail + (exponent < 0 ? "n" : "e") + Math.abs(exponent);
    }
    if (exponent < 0) return sign + "0." + "0".repeat(-exponent - 1) + digits;
    const width = exponent + 1;
    if (digits.length <= width) return sign + digits.padEnd(width, "0");
    return sign + digits.slice(0, width) + "." + digits.slice(width);
}

function createRuntime(host, file) {
    const root = {caller: null, name: null, depth: 0, bindings: new Map()};
    let procedure = null;
    let line = 1;
    let column = 1;
    const failed = Symbol();
    const stopped = Symbol();
    const numericWords = new Map();
    let x = 0, y = 0, heading = 0;
    let penDown = true, visible = true;

    function at(frame, sourceLine, sourceColumn) {
        procedure = frame.name;
        line = sourceLine;
        column = sourceColumn;
    }

    function fail(reason) {
        const message = procedure === null ? reason : reason + " in " + procedure;
        host.diagnostic?.({file, line, column, message});
        throw failed;
    }

    function poll() {
        if (host.cancelled?.()) {
            host.diagnostic?.({file, line, column, message: "Stopped!"});
            throw stopped;
        }
    }

    function execute(main) {
        try {
            main();
            return 0;
        } catch (error) {
            if (error === failed) return 1;
            if (error === stopped) return 2;
            throw error;
        }
    }

    function enter(caller, name, params, values) {
        if (caller.depth >= 32) fail("Too many nested operations");
        const bindings = new Map(params.map((param, i) => [param, values[i]]));
        return {caller, name, depth: caller.depth + 1, bindings, declarations: params.length};
    }

    function boundFrame(frame, name) {
        while (frame && !frame.bindings.has(name)) frame = frame.caller;
        return frame;
    }

    function get(frame, name) {
        const value = boundFrame(frame, name)?.bindings.get(name);
        if (value === undefined) fail(name + " has no value");
        return value;
    }

    function checkGlobal(frame, name) {
        if (frame === root && frame.bindings.size >= 254 && !frame.bindings.has(name))
            fail("Out of space");
    }

    function make(frame, name, value) {
        const owner = boundFrame(frame, name) ?? root;
        checkGlobal(owner, name);
        owner.bindings.set(name, value);
    }

    function local(frame, name, value) {
        if (frame !== root && ++frame.declarations > 128) fail("Local declaration limit exceeded");
        checkGlobal(frame, name);
        if (arguments.length === 3) frame.bindings.set(name, value);
        else if (!frame.bindings.has(name)) frame.bindings.set(name, frame === root ? undefined : null);
    }

    // Preserve the original spelling of a numeric word for PRINT and for
    // word-to-word comparisons. The compiler supplies the numeric value from
    // the interpreter's word conversion, including Pico N notation.
    function numericWord(word, number) {
        numericWords.set(word, f32(number));
        return word;
    }

    function text(value) {
        if (typeof value === "number") return formatNumber(value);
        return value ?? "";
    }

    function asNumber(value) {
        if (typeof value === "number") return value;
        return numericWords.get(value);
    }

    function numeric(name, value) {
        const number = asNumber(value);
        if (number !== undefined) return number;
        if (name === null) fail("I don't know what to do with " + text(value));
        fail(name + " doesn't like " + text(value) + " as input");
    }

    function equal(left, right) {
        if (typeof left === "string" && typeof right === "string")
            return left.toLowerCase() === right.toLowerCase();
        if (typeof left !== "number" && typeof right !== "number") return false;
        return asNumber(left) === asNumber(right);
    }

    function binary(op, name, left, right) {
        if (op === "=") return String(equal(left, right));
        if (op === "!") return String(!equal(left, right));
        const a = numeric(name, left);
        const b = numeric(name, right);
        switch (op) {
        case "+": return f32((name === "sum" ? 0 + a : a) + b);
        case "-": return f32(a - b);
        case "*": return f32(a * b);
        case "/":
            if (b === 0) fail("Can't divide by zero");
            return f32(a / b);
        case "<": return String(a < b);
        case ">": return String(a > b);
        }
    }

    function truth(name, value) {
        if (typeof value === "string") {
            if (value.toLowerCase() === "true") return true;
            if (value.toLowerCase() === "false") return false;
        }
        fail(name + " is not true or false");
    }

    function count(value) {
        const n = numeric("repeat", value);
        if (!Number.isFinite(n) || n < -2147483648 || n > 2147483647)
            fail("REPEAT count outside compiled integer range");
        return Math.trunc(n);
    }

    function require(value, name) {
        if (value === undefined) fail(name + " didn't output");
        return value;
    }

    function unused(value) {
        if (value !== undefined) fail("I don't know what to do with " + text(value));
    }

    function print(value) {
        if (!host.write || host.write(text(value)) === false || host.write("\n") === false)
            fail("Output failed");
    }

    function event(kind, x2 = x, y2 = y) {
        const e = {kind, x1: x, y1: y, x2, y2, heading, pen_down: penDown,
                   visible, pen_colour: 254, bg_colour: 255};
        if (host.turtle(e) === false) fail("Turtle host rejected event");
    }

    function turtle(command, name, value) {
        let n;
        if (value !== undefined) n = numeric(name, value);
        if (!host.turtle) fail("Turtle host unavailable");
        switch (command) {
        case "forward":
        case "back": {
            const distance = command === "back" ? -n : n;
            const radians = f32((heading % 360) * f32(f32(Math.PI) / 180));
            const x2 = f32(x + f32(f32(Math.sin(radians)) * distance));
            const y2 = f32(y + f32(f32(Math.cos(radians)) * distance));
            if (!(Math.abs(x2) <= 1e9 && Math.abs(y2) <= 1e9)) fail("Turtle out of bounds");
            if (penDown) event("line", x2, y2);
            x = x2;
            y = y2;
            event("pose");
            break;
        }
        case "left":
        case "right":
            heading = f32(heading + (command === "left" ? -n : n));
            event("pose");
            break;
        case "penup": case "pendown":
            penDown = command === "pendown";
            break;
        case "showturtle": case "hideturtle":
            visible = command === "showturtle";
            event("pose");
            break;
        case "clearscreen":
            event("clear");
            x = 0;
            y = 0;
            event("pose");
            heading = 0;
            event("pose");
            break;
        }
    }

    return {root, at, enter, get, make, local, numericWord, binary, neg: v => -numeric(null, v),
            truth, count, require, unused, print, turtle, poll, execute};
}
