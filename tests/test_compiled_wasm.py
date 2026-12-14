#!/usr/bin/env python3
"""Compile emitted C99 to standalone Wasm and execute the relocated application in Node/WASI."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

from test_compiler_stars import star_edges
from test_palette_data import colour_values


ROOT = Path(__file__).resolve().parents[1]
FLAGS = ["-std=c99", "-O2", "-sSTANDALONE_WASM=1", "-sSUPPORT_LONGJMP=wasm",
         "-sALLOW_MEMORY_GROWTH=0", "-sINITIAL_MEMORY=2097152", "-sSTACK_SIZE=262144"]

RUNNER = """
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { WASI } from 'node:wasi';
const wasi = new WASI({ version: 'preview1', returnOnExit: true });
const module = await WebAssembly.compile(readFileSync(process.argv[1]));
const allowed = new Set(['proc_exit', 'fd_close', 'fd_write', 'fd_seek']);
const inspect = process.argv[2] === 'inspect';
if (inspect || process.argv[2] === 'stdin') allowed.add('fd_read');
for (const imp of WebAssembly.Module.imports(module)) {
    if (imp.module !== 'wasi_snapshot_preview1' || !allowed.has(imp.name))
        throw Error('unexpected import: ' + imp.module + '.' + imp.name);
}
const instance = await WebAssembly.instantiate(module, wasi.getImportObject());
if (instance.exports.memory.buffer.byteLength !== 2097152) throw Error('unexpected memory size');
if (inspect) {
    assert.equal(typeof instance.exports._start, 'function');
    assert.throws(() => instance.exports.memory.grow(1), RangeError);
} else {
    process.exitCode = wasi.start(instance);
}
"""

# Both logo_run calls execute in one module instance. Cancellation must unwind
# the first run's empty loop while a computed list is bound in its workspace.
RESTART_HOST = '''
#define LOGO_NO_MAIN
#include "program.c"

typedef struct { unsigned polls; bool stop; } Probe;
static bool cancel(void *ctx) {
    Probe *p = ctx;
    return ++p->polls == 4 && p->stop;
}
static bool write_bytes(void *ctx, const char *s, size_t size) {
    (void)ctx;
    return fwrite(s, 1, size, stdout) == size;
}
int main(void) {
    Probe p = { .stop = true };
    LogoHost host = { .context = &p, .write = write_bytes, .cancelled = cancel };
    int status = logo_run(&host);
    if (status != 2 || p.polls != 4) return 10;
    p = (Probe){0};
    return logo_run(&host);
}
'''

# A guest for the browser host's WASI contract. Return a distinct exit status
# for each failed assertion; ordinary Logo applications never supply raw iovecs.
READ_PROBE = '''
#include <stdint.h>
typedef struct { void *base; uint32_t size; } Vec;
__attribute__((import_module("wasi_snapshot_preview1"), import_name("fd_read")))
extern int read_vec(int fd, Vec *vectors, uint32_t count, uint32_t *nread);
__attribute__((import_module("wasi_snapshot_preview1"), import_name("fd_close")))
extern int close_fd(int fd);
int main(void) {
    unsigned char out[4] = {7, 7, 7, 7};
    uint32_t n = 42;
    void *bad = (void *)(uintptr_t)UINT32_MAX;
    Vec v[2] = { {out, 1}, {bad, 8} };
    if (read_vec(1, v, 1, &n) != 8) return 1;
    if (read_vec(0, bad, 1, &n) != 21) return 2;
    if (read_vec(0, v, 1, bad) != 21) return 3;
    if (read_vec(0, v, 2, &n) != 21 || out[0] != 7 || n != 42) return 4;
    if (read_vec(0, v, 0, &n) || n) return 5;
    // The first destination overlaps the second descriptor. All five bytes
    // must still reach their original destinations in order, even on short read.
    v[0] = (Vec){ &v[1], 2 };
    v[1] = (Vec){ out, 4 };
    if (read_vec(0, v, 2, &n) || n != 5) return 6;
    unsigned char *first = (unsigned char *)&v[1];
    if (first[0] != 0 || first[1] != 0x81 ||
        out[0] != 0x42 || out[1] != 0xf0 || out[2] != 0x99 || out[3] != 7) return 7;
    if (read_vec(0, v, 1, &n) || n) return 8;
    if (close_fd(0) || read_vec(0, v, 1, &n) != 8 || close_fd(0) != 8) return 9;
    return 0;
}
'''


def run(args, cwd, timeout=90, stdin=None):
    return subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          stdin=subprocess.DEVNULL if stdin is None else None, input=stdin,
                          timeout=timeout, check=False)


def require_success(args, cwd):
    result = run(args, cwd)
    if result.returncode:
        raise RuntimeError(f"{args} failed ({result.returncode}): {result.stderr.decode(errors='replace')}")
    return result


def observations(result):
    return result.returncode, result.stdout, result.stderr


def check_svg(native, wasm, expected, console, palette=None):
    ns = "{http://www.w3.org/2000/svg}"
    for target, result in [("native C", native), ("Wasm", wasm)]:
        if result.returncode or result.stderr != console:
            raise AssertionError(f"{target} SVG host failed: {observations(result)!r}")
        root = ET.fromstring(result.stdout)
        if root.tag != ns + "svg" or root.get("viewBox") != "0 0 640 480":
            raise AssertionError(f"{target}: invalid SVG viewport")
        if palette is None:
            if len(root) != 1:
                raise AssertionError(f"{target}: unexpected SVG element")
        else:
            if (len(root) != 2 or root[0].tag != ns + "rect" or
                    root[0].attrib != {"width": "640", "height": "480", "fill": "#000000"}):
                raise AssertionError(f"{target}: wrong star field background")
        group = root[-1]
        if (group.tag != ns + "g" or group.get("transform") != "translate(320 240) scale(1 -1)"
                or len(group) != len(expected)):
            raise AssertionError(f"{target}: invalid drawing group or segment count")
        for line, ideal in zip(group, expected):
            coords = [float(line.attrib[k]) for k in ("x1", "y1", "x2", "y2")]
            if line.tag != ns + "line" or not all(math.isclose(a, b, rel_tol=0.0, abs_tol=0.0001)
                                                  for a, b in zip(coords, ideal[:4])):
                raise AssertionError(f"{target}: segment {coords} differs from {ideal}")
            if palette is not None and line.get("stroke") != f"#{palette[ideal[4]]:06x}":
                raise AssertionError(f"{target}: wrong stroke for palette index {ideal[4]}")
    print(f"SVG: {len(expected)} ordered segments, native/Wasm byte-identical: {native.stdout == wasm.stdout}")


def check_svg_wrap_budget(compiler, cc):
    # The first command spans exactly 1,024 viewports. It ends back at the
    # centre, so the next command exceeds the host's limit by one Logo unit.
    with tempfile.TemporaryDirectory(prefix="Logo SVG wrap limit ") as directory:
        work = Path(directory)
        (work / "program.lgo").write_text('wrap\nsetpos [655360 0]\nsetpos [655361 0]\nprint "after\n')
        require_success([compiler, "program.lgo", "-o", "program.c"], work)
        require_success([cc, "-std=c99", "-O2", "-DLOGO_NO_MAIN", "-include", "program.c",
                         ROOT / "examples/compiler/svg_host.c", "-lm", "-o", "draw"], work)
        result = run([work / "draw"], work)
        if result.returncode != 1 or result.stderr != b"program.lgo:3:1: Turtle host rejected event\n":
            raise AssertionError(f"unexpected SVG host refusal: {result.returncode}, {result.stderr!r}")
        lines = ET.fromstring(result.stdout).findall(".//{http://www.w3.org/2000/svg}line")
        expected = [(0, 320)] + [(-320, 320)] * 1023 + [(-320, 0)]
        actual = [(float(line.get("x1")), float(line.get("x2"))) for line in lines]
        if actual != expected:
            raise AssertionError("SVG host lost earlier edges or drew part of the rejected stroke")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", required=True, type=Path)
    parser.add_argument("--oracle", required=True, type=Path)
    parser.add_argument("--emcc", default="emcc")
    parser.add_argument("--node", default="node")
    parser.add_argument("--cc", default="cc")
    parser.add_argument("--keep-modules", type=Path, metavar="DIR",
                        help="save each validated application as DIR/<case-name>.wasm")
    args = parser.parse_args()
    compiler, oracle = args.compiler.resolve(), args.oracle.resolve()
    emcc, node = shutil.which(args.emcc), shutil.which(args.node)
    cc = shutil.which(args.cc)
    if not emcc or not node or not cc:
        parser.error("emcc, Node and a native C compiler are required")
    if args.keep_modules is not None:
        args.keep_modules.mkdir(parents=True, exist_ok=True)
    version = require_success([emcc, "--version"], ROOT).stdout.decode().splitlines()[0]
    print(version)
    print("Node", require_success([node, "--version"], ROOT).stdout.decode().strip())
    print("Application flags:", " ".join(FLAGS))

    check_svg_wrap_budget(compiler, cc)

    semantics = (ROOT / "tests/fixtures/compiler/semantics.lgo").read_bytes()
    archive = ROOT / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"
    with zipfile.ZipFile(archive) as reviewed:
        hello = reviewed.read("samples/hello")
        square = reviewed.read("samples/square")
        stars = reviewed.read("samples/stars")
        parcel_game = reviewed.read("games/parcel")
        parcel = parcel_game.splitlines(keepends=True)
    # Run through the first real prompt for each weight. Reuse the game's
    # own closing bracket, END and invocation after omitting its input body.
    parcel_prompts = b"".join([*parcel[:10], parcel[23], *parcel[25:]])
    prompt_output = (b"Four parcels weigh 2 3 4 5. Balance the two shelves.\n" +
                     b"".join(f"Parcel weight {n} Choose blue or gold.\n".encode("ascii")
                              for n in (2, 3, 4, 5)))
    fixtures = ROOT / "tests/fixtures/compiler"
    parcel_scenarios = [(case["name"], case["stdin"].encode(), (0, case["stdout"].encode(), b""))
                        for case in json.loads((fixtures / "parcel-transcripts.json").read_text())]
    input_scenarios = {
        "archived-parcel": parcel_scenarios,
        "terminal-readword": [("blank then EOF", b"\n", (0, b"false\ntrue\n", b""))],
        "http-element-overflow": [("one byte beyond retained word limit", b"x" * 249 + b"\n",
                                   (1, b"", b"program.lgo:1:7: File Http.Element is too big\n"))],
        "pfs-parentlink-input": [
            ("navigation at 255 bytes", b"/" + b"a" * 200 + b"/child\n",
             (0, b"<nav class=toolbar><a href=/" + b"a" * 200 + b">Parent directory</a></nav>\n", b"")),
            ("navigation at 256 bytes", b"/" + b"a" * 201 + b"/child\n",
             (1, b"", b"program.lgo:16:13: Out of space in pfs.parentlink\n")),
        ],
    }
    row_helpers = (fixtures / "pfs-rows.lgo").read_bytes().split(b"\n; Qualification vectors\n", 1)[0]
    row_boundaries = json.loads((fixtures / "pfs-rows-boundaries.json").read_text())
    row_cases = {case["name"]: case for case in row_boundaries}
    for case in row_boundaries:
        diagnostic = case.get("diagnostic")
        stderr = (f"program.lgo:{diagnostic['line']}:{diagnostic['column']}: {diagnostic['cause']}\n"
                  .encode("ascii") if diagnostic else b"")
        input_scenarios[case["name"]] = [(case["name"], case["stdin"].encode("ascii"),
                                         (case["status"], case["stdout"].encode("ascii"), stderr))]
    drawing = json.loads((ROOT / "tests/fixtures/compiler/squares-trace.json").read_text())
    reset = json.loads((ROOT / "tests/fixtures/compiler/turtle-reset.json").read_text())
    placements = json.loads((fixtures / "stars-seed42.json").read_text())["placements"]
    palette = colour_values((ROOT / "devices/palette.h").read_text(), 6)
    svg_segments = {
        "archived-stars": list(star_edges(placements)),
        "turtle-svg": drawing["segments"],
        "wrap-viewport": json.loads((fixtures / "svg-wrap-viewport.json").read_text())["segments"],
        "archived-square": [[0, 0, 0, 80], [0, 80, 80, 80], [80, 80, 80, 0], [80, 0, 0, 0]],
        "turtle-reset": reset["visible_segments"],
    }
    cases = [
        ("archived-hello", hello, (0, b"Hello from Pico Logo\n", b"")),
        ("literal-lists", b'to relay :x\noutput :x\nend\n'
         b'print relay [Words [007 :ref] "099 []]\nprint []\n'
         b'print [A [B]] = [a [b]]\nprint [01] = [1]\n',
         (0, b'Words [007 :ref] "099 []\n\ntrue\nfalse\n', b"")),
        ("computed-lists", (fixtures / "computed-lists.lgo").read_bytes(),
         (0, (fixtures / "computed-lists.stdout").read_bytes(), b"")),
        ("word-member", (fixtures / "word-member.lgo").read_bytes(),
         (0, (fixtures / "word-member.stdout").read_bytes(), b"")),
        ("pfs-parent", (fixtures / "pfs-parent.lgo").read_bytes(),
         (0, (fixtures / "pfs-parent.stdout").read_bytes(), b"")),
        ("pfs-ext", (fixtures / "pfs-ext.lgo").read_bytes(),
         (0, (fixtures / "pfs-ext.stdout").read_bytes(), b"")),
        ("pfs-mime", (fixtures / "pfs-mime.lgo").read_bytes(),
         (0, (fixtures / "pfs-mime.stdout").read_bytes(), b"")),
        ("bar-word", (fixtures / "bar-word.lgo").read_bytes(),
         (0, (fixtures / "bar-word.stdout").read_bytes(), b"")),
        ("pfs-page", (fixtures / "pfs-page.lgo").read_bytes(),
         (0, (fixtures / "pfs-page.stdout").read_bytes(), b"")),
        ("pfs-head", (fixtures / "pfs-head.lgo").read_bytes(),
         (0, (fixtures / "pfs-head.stdout").read_bytes(), b"")),
        ("list-lput", (fixtures / "list-lput.lgo").read_bytes(),
         (0, (fixtures / "list-lput.stdout").read_bytes(), b"")),
        ("http-element", (fixtures / "http-element.lgo").read_bytes(),
         (0, (fixtures / "http-element.stdout").read_bytes(), b"")),
        ("http-element-boundary", (fixtures / "http-element-boundary.lgo").read_bytes(),
         (0, (fixtures / "http-element-boundary.stdout").read_bytes(), b"")),
        ("pfs-parentlink", (fixtures / "pfs-parentlink.lgo").read_bytes(),
         (0, (fixtures / "pfs-parentlink.stdout").read_bytes(), b"")),
        ("pfs-script", (fixtures / "pfs-script.lgo").read_bytes(),
         (0, (fixtures / "pfs-script.stdout").read_bytes(), b"")),
        ("utf8-word", (fixtures / "utf8-word.lgo").read_bytes(),
         (0, (fixtures / "utf8-word.stdout").read_bytes(), b"")),
        ("pfs-rows", (fixtures / "pfs-rows.lgo").read_bytes(),
         (0, (fixtures / "pfs-rows.stdout").read_bytes(), b"")),
        ("http-element-odd", b'print (HtTp.ElEmEnT "a "x "href)\n',
         (1, b"", b"program.lgo:1:8: Not enough inputs to HtTp.ElEmEnT\n")),
        ("http-element-number", b'print Http.Element "a 7\n',
         (1, b"", b"program.lgo:1:7: Http.Element doesn't like 7 as input\n")),
        ("http-element-overflow", b'print Http.Element "p readword\n', None),
        ("pfs-parentlink-input", (fixtures / "pfs-parentlink.lgo").read_bytes().split(b'\nprint count', 1)[0] +
         b'\nprint pfs.parentlink readword\n', None),
        ("http-element-cancel", (fixtures / "http-element-cancel.lgo").read_bytes(),
         (0, b"cancelled\nrestarted\n", b"")),
        ("page-literal-boundary", (fixtures / "page-literal-boundary.lgo").read_bytes(),
         (0, (fixtures / "page-literal-boundary.stdout").read_bytes(), b"")),
        ("pfs-ext-depth", (fixtures / "pfs-ext-depth.lgo").read_bytes(),
         (1, b"start\n", b"program.lgo:6:6: Too many nested operations in pfs.ext\n")),
        ("pfs-ext-cancel", (fixtures / "pfs-ext-cancel.lgo").read_bytes(),
         (0, b"cancelled\nrestarted\n", b"")),
        ("archived-parcel-prompts", parcel_prompts, (0, prompt_output, b"")),
        ("archived-parcel", parcel_game, None),
        ("terminal-readword", b'repeat 2 [print list? readword]\n', None),
        ("predicates", (ROOT / "tests/fixtures/compiler/predicates.lgo").read_bytes(),
         (0, b"3\ntrue\n9\nfalse\ntrue\nfalse\ntrue\nfalse\ntrue\nfalse\ntrue\nfalse\n"
          b"3\n4\ntrue\nfalse\ntrue\nfalse\n", b"")),
        ("parcel-block", (ROOT / "tests/fixtures/compiler/parcel-block.lgo").read_bytes(),
         (0, b"1\n2\n3\n4\n7\nDelivery ended.\n", b"")),
        ("item", (ROOT / "tests/fixtures/compiler/item.lgo").read_bytes(),
         (0, b"2\n003\nblue [gold]\n\nO\n2\n6\ngold\ntrue\ntrue\nfalse\ntrue\n6\n", b"")),
        ("boundary-n", b'print 1n2147483648\nmake "x item 1 [1n2147483648]\n'
         b'print :x\nprint sum :x 0\nprint 100n2\n',
         (0, b"0\n1n2147483648\n0\n1\n", b"")),
        ("boundary-item", b'print "before\nprint ItEm "2147483648 [a b]\nprint "after\n',
         (1, b"before\n", b"program.lgo:2:7: ItEm doesn't like 2147483648 as input\n")),
        ("block-runtime-error", b'to weigh\n  repeat 3 [\n    print repcount\n'
         b'    if repcount = 2 [\n      print 1 / 0\n    ]\n  ]\nend\nweigh\n',
         (1, b"1\n2\n", b"program.lgo:5:15: Can't divide by zero in weigh\n")),
        ("semantics", semantics, (0, b"5\n90\n0\n-1\n120\n9\n3\ndone\n", b"")),
        ("runtime-error", b'print "before\nprint 1 / 0\nprint "after\n',
         (1, b"before\n", b"program.lgo:2:9: Can't divide by zero\n")),
        ("turtle-svg", (ROOT / "examples/compiler/squares.lgo").read_bytes(), (0, b"", b"")),
        ("archived-stars", stars + b"\n(rerandom 42)\nstars\n", (0, b"", b"")),
        ("archived-square", square, (0, b"Square complete\n", b"")),
        ("wrap-viewport", (fixtures / "svg-wrap-viewport.lgo").read_bytes(), (0, b"", b"")),
        ("turtle-reset", ("\n".join(reset["instructions"]) + "\n").encode("ascii"), (0, b"", b"")),
        ("cancel-restart", b'make "message sentence [start] []\n'
         b'print :message\nrepeat 12 []\nprint "done\n',
         (0, b"start\nstart\ndone\n", b"")),
    ]
    cases.extend((case["name"], row_helpers + b"\n" + case["tail"].encode("ascii"), None)
                 for case in row_boundaries)
    for name, source, expected in cases:
        with tempfile.TemporaryDirectory(prefix="Logo application ") as directory:
            work = Path(directory)
            (work / "program.lgo").write_bytes(source)
            scenarios = input_scenarios.get(name, [(name, None, expected)])
            for label, stdin, wanted in scenarios:
                native = run([oracle, "program.lgo"], work, stdin=stdin)
                expected_native = wanted
                if name == "runtime-error":
                    expected_native = (1, b"before\n", b"program.lgo:2: Can't divide by zero\n")
                elif name == "boundary-item":
                    expected_native = (1, b"before\n", b"program.lgo:2: ItEm doesn't like 2147483648 as input\n")
                elif name == "block-runtime-error":
                    expected_native = (1, b"1\n2\n", b"program.lgo:9: Can't divide by zero in weigh\n")
                elif name == "cancel-restart":
                    expected_native = (0, b"start\ndone\n", b"")
                elif name == "pfs-ext-depth":
                    # The interpreter reuses its frame; the compiled profile
                    # deliberately keeps its existing 32-call resource bound.
                    expected_native = (0, b"start\ntxt\nunreachable\n", b"")
                elif name in ("pfs-ext-cancel", "http-element-cancel"):
                    expected_native = (0, b"start\ndone\n", b"")
                elif name == "pfs-parentlink-input" and wanted[0]:
                    expected_native = (1, b"", b"program.lgo:19: Out of space in pfs.parentlink\n")
                elif name in row_cases and wanted[0]:
                    cause = row_cases[name]["diagnostic"]["cause"]
                    expected_native = (wanted[0], wanted[1],
                                       f"program.lgo:{len(source.splitlines())}: {cause}\n".encode("ascii"))
                elif name in ("http-element-odd", "http-element-number", "http-element-overflow"):
                    # The interpreter diagnoses the same primitive/cause but
                    # reports the physical file line without a source column.
                    expected_native = (wanted[0], wanted[1],
                                       b"program.lgo:1: " + wanted[2].split(b": ", 1)[1])
                if observations(native) != expected_native:
                    raise AssertionError(f"{label} interpreter: {observations(native)!r}")

            require_success([compiler, "program.lgo", "-o", "program.c"], work)
            sources = ["program.c"]
            native_svg = None
            if name in svg_segments:
                sources = ["-DLOGO_NO_MAIN", "-include", "program.c", ROOT / "examples/compiler/svg_host.c"]
                require_success([cc, "-std=c99", "-O2", *sources, "-lm", "-o", "draw"], work)
                native_svg = run([work / "draw"], work)
            if name == "cancel-restart":
                sources = ["restart.c"]
                (work / "restart.c").write_text(RESTART_HOST, encoding="ascii")
            if name in ("pfs-ext-cancel", "http-element-cancel"):
                sources = ["restart.c"]
                (work / "restart.c").write_bytes((fixtures / "crispllvm-cancel-host.c").read_bytes())
            require_success([emcc, *FLAGS, *sources, "-o", "program.wasm"], work)
            relocated = work / "relocated λ"
            relocated.mkdir()
            module = relocated / "program.wasm"
            (work / "program.wasm").replace(module)
            (work / "program.lgo").unlink()
            (work / "program.c").unlink()
            for label, stdin, wanted in scenarios:
                command = [node, "--no-warnings", "--input-type=module", "-e", RUNNER, module.name]
                if stdin is not None:
                    command.append("stdin")
                result = run(command, relocated, timeout=15, stdin=stdin)
                if native_svg is not None:
                    # The SVG host writes Logo console output to stderr.
                    check_svg(native_svg, result, svg_segments[name], wanted[1],
                              palette if name == "archived-stars" else None)
                    if name == "archived-stars" and args.keep_modules is not None:
                        (args.keep_modules / "archived-stars.svg").write_bytes(result.stdout)
                elif observations(result) != wanted:
                    raise AssertionError(f"{label} application: {observations(result)!r}")
                if name == "archived-parcel":
                    print(f"{name} {label}: matched interpreter, {len(wanted[1])} stdout bytes")
            data = module.read_bytes()
            if args.keep_modules is not None:
                (args.keep_modules / f"{name}.wasm").write_bytes(data)
            print(f"{name}: passed, {len(data)} bytes, sha256 {hashlib.sha256(data).hexdigest()}")

    if args.keep_modules is not None:
        probes = args.keep_modules.resolve() / "browser-probes"
        probes.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="Logo browser host ") as directory:
            work = Path(directory)
            (work / "probe.c").write_text(READ_PROBE, encoding="ascii")
            require_success([emcc, *FLAGS, "probe.c", "-o", probes / "fd-read.wasm"], work)
            require_success([emcc, *FLAGS, fixtures / "live-input.c", "-o", probes / "live-input.wasm"], work)
            # The parent browser worker test stops this generated application.
            # It cannot be executed as a normal terminating Node/WASI case.
            shutil.copyfile(fixtures / "occupied-loop.lgo", work / "program.lgo")
            require_success([compiler, "program.lgo", "-o", "program.c"], work)
            module = args.keep_modules.resolve() / "occupied-loop.wasm"
            require_success([emcc, *FLAGS, "program.c", "-o", module], work)
            require_success([node, "--no-warnings", "--input-type=module", "-e", RUNNER,
                             module, "inspect"], work)


if __name__ == "__main__":
    main()
