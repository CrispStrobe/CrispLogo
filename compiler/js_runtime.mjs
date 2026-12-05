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

// A decimal immediately above a binary32 midpoint can round to that midpoint
// in binary64. Convert the bounded source word as an exact decimal ratio and
// perform the single round-to-nearest, ties-to-even required by strtof.
function decimalFloat(mantissa, exponent) {
    const dot = mantissa.indexOf(".");
    if (dot >= 0) exponent -= mantissa.length - dot - 1;
    const digits = mantissa.replace(".", "").replace(/^0+/, "");
    if (!digits || digits.length + exponent < -45) return 0;
    if (digits.length + exponent > 39) return Infinity;
    let num = BigInt(digits), den = 1n;
    if (exponent > 0) num *= 10n ** BigInt(exponent);
    if (exponent < 0) den = 10n ** BigInt(-exponent);
    let binaryExponent = num.toString(2).length - den.toString(2).length;
    if (binaryExponent >= 0 ? num < (den << BigInt(binaryExponent))
                            : (num << BigInt(-binaryExponent)) < den) binaryExponent--;
    const unit = Math.max(-149, binaryExponent - 23);
    if (unit > 0) den <<= BigInt(unit);
    if (unit < 0) num <<= BigInt(-unit);
    let rounded = num / den;
    const twiceRemainder = (num % den) * 2n;
    if (twiceRemainder > den || (twiceRemainder === den && (rounded & 1n))) rounded++;
    return f32(Number(rounded) * 2 ** unit);
}

const numericWord = /^([+-]?)(\d+\.?\d*|\.\d+)(?:[eE]([+-]?\d+)|[nN](\d+))?$/;
function asLogoNumber(value) {
    if (typeof value === "number") return value;
    if (typeof value !== "string") return undefined;
    const match = numericWord.exec(value);
    if (!match) return undefined;
    let number = decimalFloat(match[2], Number(match[3] || 0));
    if (match[4]) {
        // The largest binary32 mantissa reaches zero within 84 divisions.
        const divisions = Math.min(84, Number(match[4]));
        for (let i = 0; i < divisions && number !== 0; i++) number = f32(number / 10);
    }
    return match[1] === "-" ? -number : number;
}

function logoText(value) {
    if (typeof value === "number") return formatLogoNumber(value);
    return value === emptyLocal ? "" : value;
}

function equalLogoValues(left, right) {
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

    function numeric(value, spelling) {
        const n = asLogoNumber(value);
        if (n !== undefined) return n;
        if (!spelling) fail("I don't know what to do with " + logoText(value));
        fail(spelling + " doesn't like " + logoText(value) + " as input");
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
        print(value) {
            if (!host.write || host.write(logoText(value) + "\n") === false) fail("Output failed");
        },
        truth(spelling, value) {
            if (typeof value === "string") {
                if (/^true$/i.test(value)) return true;
                if (/^false$/i.test(value)) return false;
            }
            fail(spelling + " is not true or false");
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
