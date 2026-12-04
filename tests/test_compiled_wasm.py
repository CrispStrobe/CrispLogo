#!/usr/bin/env python3
"""Compile emitted C99 to standalone Wasm and execute the relocated application in Node/WASI."""

import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
FLAGS = ["-std=c99", "-O2", "-sSTANDALONE_WASM=1", "-sSUPPORT_LONGJMP=wasm",
         "-sALLOW_MEMORY_GROWTH=0", "-sINITIAL_MEMORY=2097152", "-sSTACK_SIZE=262144"]

RUNNER = """
import { readFileSync } from 'node:fs';
import { WASI } from 'node:wasi';
const wasi = new WASI({ version: 'preview1', returnOnExit: true });
const module = await WebAssembly.compile(readFileSync(process.argv[1]));
const allowed = new Set(['proc_exit', 'fd_close', 'fd_write', 'fd_seek']);
for (const imp of WebAssembly.Module.imports(module)) {
    if (imp.module !== 'wasi_snapshot_preview1' || !allowed.has(imp.name))
        throw Error('unexpected import: ' + imp.module + '.' + imp.name);
}
const instance = await WebAssembly.instantiate(module, wasi.getImportObject());
if (instance.exports.memory.buffer.byteLength !== 2097152) throw Error('unexpected memory size');
process.exitCode = wasi.start(instance);
"""

# Both logo_run calls execute in one module instance. Cancellation must unwind
# the first run's empty loop without resuming its final PRINT.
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


def run(args, cwd, timeout=90):
    return subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          stdin=subprocess.DEVNULL, timeout=timeout, check=False)


def require_success(args, cwd):
    result = run(args, cwd)
    if result.returncode:
        raise RuntimeError(f"{args} failed ({result.returncode}): {result.stderr.decode(errors='replace')}")
    return result


def observations(result):
    return result.returncode, result.stdout, result.stderr


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", required=True, type=Path)
    parser.add_argument("--oracle", required=True, type=Path)
    parser.add_argument("--emcc", default="emcc")
    parser.add_argument("--node", default="node")
    args = parser.parse_args()
    compiler, oracle = args.compiler.resolve(), args.oracle.resolve()
    emcc, node = shutil.which(args.emcc), shutil.which(args.node)
    if not emcc or not node:
        parser.error("both emcc and Node are required")
    version = require_success([emcc, "--version"], ROOT).stdout.decode().splitlines()[0]
    print(version)
    print("Node", require_success([node, "--version"], ROOT).stdout.decode().strip())
    print("Application flags:", " ".join(FLAGS))

    semantics = (ROOT / "tests/fixtures/compiler/semantics.lgo").read_bytes()
    cases = [
        ("semantics", semantics, (0, b"5\n90\n0\n-1\n120\n9\n3\ndone\n", b"")),
        ("runtime-error", b'print "before\nprint 1 / 0\nprint "after\n',
         (1, b"before\n", b"program.lgo:2:9: Can't divide by zero\n")),
        ("cancel-restart", b'print "start\nrepeat 12 []\nprint "done\n',
         (0, b"start\nstart\ndone\n", b"")),
    ]
    for name, source, expected in cases:
        with tempfile.TemporaryDirectory(prefix="Logo application ") as directory:
            work = Path(directory)
            (work / "program.lgo").write_bytes(source)
            native = run([oracle, "program.lgo"], work)
            expected_native = expected
            if name == "runtime-error":
                expected_native = (1, b"before\n", b"program.lgo:2: Can't divide by zero\n")
            elif name == "cancel-restart":
                expected_native = (0, b"start\ndone\n", b"")
            if observations(native) != expected_native:
                raise AssertionError(f"{name} interpreter: {observations(native)!r}")

            require_success([compiler, "program.lgo", "-o", "program.c"], work)
            entry = "program.c"
            if name == "cancel-restart":
                entry = "restart.c"
                (work / entry).write_text(RESTART_HOST, encoding="ascii")
            require_success([emcc, *FLAGS, entry, "-o", "program.wasm"], work)
            relocated = work / "relocated λ"
            relocated.mkdir()
            module = relocated / "program.wasm"
            (work / "program.wasm").replace(module)
            (work / "program.lgo").unlink()
            (work / "program.c").unlink()
            result = run([node, "--no-warnings", "--input-type=module", "-e", RUNNER, module.name],
                         relocated, timeout=15)
            if observations(result) != expected:
                raise AssertionError(f"{name} application: {observations(result)!r}")
            data = module.read_bytes()
            print(f"{name}: passed, {len(data)} bytes, sha256 {hashlib.sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
