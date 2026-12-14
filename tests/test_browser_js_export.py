#!/usr/bin/env python3
"""Edit Logo in the local browser compiler, download ES modules and run them offline."""
# Copyright 2026 CrispLogo contributors. MIT; see LICENSE.
import argparse
from contextlib import contextmanager
import hashlib
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
from urllib.parse import urlsplit
from zipfile import ZipFile

from playwright.sync_api import Error as PlaywrightError, expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
RUNTIME_FILES = ("compile-logo.mjs", "compiler-worker.mjs", "logoc.mjs", "logoc.wasm")
COMPILER_CSP = ("default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; "
                "worker-src 'self'; connect-src 'self'; style-src 'self'")
APPLICATION_CSP = "default-src 'none'; script-src 'self'; worker-src 'none'; connect-src 'none'"
HOST = """import {runLogo} from './lesson.mjs';
const input = %s;
let position = 0;
let stdout = '';
const diagnostics = [];
let strokes = 0, wraps = 0, last;
const status = runLogo({
    viewport: {width: 320, height: 320},
    turtle(event) {
        if (event.kind === 'line') strokes++;
        if (event.kind === 'wrap') wraps++;
        last = [event.kind, event.x2, event.y2, event.heading];
    },
    readByte() { return position < input.length ? input[position++] : -1; },
    write(text) { stdout += text; return true; },
    diagnostic(error) { diagnostics.push(error); }
});
const drawing = last && {strokes, wraps, last};
document.querySelector('output').textContent = JSON.stringify({stdout, status, diagnostics, drawing});
"""


@contextmanager
def serve_compiler(directory):
    requests = []

    class Handler(SimpleHTTPRequestHandler):
        extensions_map = {**SimpleHTTPRequestHandler.extensions_map,
                          ".mjs": "text/javascript", ".wasm": "application/wasm"}

        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(directory), **kwargs)

        def log_request(self, code="-", size="-"):
            requests.append((urlsplit(self.path).path, int(code)))

        def end_headers(self):
            self.send_header("Content-Security-Policy", COMPILER_CSP)
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", requests
        finally:
            server.shutdown()
            thread.join()


def compile_native(source, directory, compiler):
    (directory / "lesson.lgo").write_text(source, encoding="utf-8")
    return subprocess.run([compiler, "--target", "js", "lesson.lgo", "-o", "native.mjs"],
                          cwd=directory, capture_output=True, text=True, timeout=15)


def download_module(page, destination):
    with page.expect_download(timeout=15000) as pending:
        page.locator("#download").click()
    download = pending.value
    assert download.suggested_filename == "lesson.mjs", download.suggested_filename
    download.save_as(destination)
    assert download.failure() is None


def edit_and_download(browser, origin, work, compiler, oracle, ceildiv_fixture, bcd_fixture=None):
    context = browser.new_context(accept_downloads=True, service_workers="block")
    outside = []
    def restrict(route):
        if urlsplit(route.request.url).scheme in ("http", "https") and not route.request.url.startswith(origin + "/"):
            outside.append(route.request.url)
            route.abort()
        else:
            route.continue_()
    context.route("**/*", restrict)
    page = context.new_page()
    page_errors = []
    page.on("pageerror", lambda error: page_errors.append(str(error)))
    page.goto(origin + "/index.html")
    field, compile_button = page.locator("#source"), page.locator("#compile")
    status, link = page.locator("#diagnostic"), page.locator("#download")
    assert not link.is_visible()
    original = field.input_value()
    changed_literal = original.replace("print double 21", "print double 24")
    changed_body = changed_literal.replace("output product 2 :n", "output sum 2 :n")
    fixture = ROOT / "tests/fixtures/compiler/computed-lists.lgo"
    archive = ROOT / "docs/qualification/receipts/2026-12-04-mit-source/pico-logo-example-sources.zip"
    with ZipFile(archive) as reviewed:
        parcel = reviewed.read("games/parcel").decode("utf-8")
        stars = reviewed.read("samples/stars").decode("utf-8") + "\n(rerandom 42)\nstars\n"
    # The three-engine application suite compares every C99 event. Also check
    # the two downloaded drawings after offline reload.
    drawings = {
        "wrap-viewport": {"strokes": 5, "wraps": 3, "last": ["pose", 60, -52, 45]},
        "stars": {"strokes": 250, "wraps": 1, "last": ["wrap", 36, -35, 36000]},
        "startup-drawing": {"strokes": 145, "wraps": 10, "last": ["wrap", 5, -7, 37]},
    }
    transcripts = json.loads(fixture.with_name("parcel-transcripts.json").read_text(encoding="utf-8"))
    balanced = next(row for row in transcripts if row["name"] == "balanced")
    examples = (("original", original, "", "42\n"), ("literal", changed_literal, "", "48\n"),
                ("computed-lists", fixture.read_text(encoding="utf-8"), "",
                 fixture.with_suffix(".stdout").read_text(encoding="utf-8")),
                ("startup-int", fixture.with_name("startup-int.lgo").read_text(encoding="utf-8"), "",
                 fixture.with_name("startup-int.stdout").read_text(encoding="utf-8")),
                ("startup-abs", fixture.with_name("startup-abs.lgo").read_text(encoding="utf-8"), "",
                 fixture.with_name("startup-abs.stdout").read_text(encoding="utf-8")),
                ("startup-sin", fixture.with_name("startup-sin.lgo").read_text(encoding="utf-8"), "",
                 fixture.with_name("startup-sin.stdout").read_text(encoding="utf-8")),
                ("startup-remainder", fixture.with_name("startup-remainder.lgo").read_text(encoding="utf-8"), "",
                 fixture.with_name("startup-remainder.stdout").read_text(encoding="utf-8")),
                ("startup-while", fixture.with_name("startup-while.lgo").read_text(encoding="utf-8"), "",
                 fixture.with_name("startup-while.stdout").read_text(encoding="utf-8")),
                ("startup-before", fixture.with_name("startup-before.lgo").read_text(encoding="utf-8"), "",
                 fixture.with_name("startup-before.stdout").read_text(encoding="utf-8")),
                ("startup-first", fixture.with_name("startup-first.lgo").read_text(encoding="utf-8"), "",
                 fixture.with_name("startup-first.stdout").read_text(encoding="utf-8")),
                ("startup-reverse", fixture.with_name("startup-reverse.lgo").read_text(encoding="utf-8"), "",
                 fixture.with_name("startup-reverse.stdout").read_text(encoding="utf-8")),
                ("startup-fput", fixture.with_name("startup-fput.lgo").read_text(encoding="utf-8"), "",
                 fixture.with_name("startup-fput.stdout").read_text(encoding="utf-8")),
                ("startup-butfirst", fixture.with_name("startup-butfirst.lgo").read_text(encoding="utf-8"), "",
                 fixture.with_name("startup-butfirst.stdout").read_text(encoding="utf-8")),
                ("startup-sort", fixture.with_name("startup-sort.lgo").read_text(encoding="utf-8"), "",
                 fixture.with_name("startup-sort.stdout").read_text(encoding="utf-8")),
                ("startup-drawing", fixture.with_name("startup-drawing.lgo").read_text(encoding="utf-8"), "", ""),
                ("stars-random", fixture.with_name("stars-random.lgo").read_text(encoding="utf-8"), "",
                 fixture.with_name("stars-random.stdout").read_text(encoding="utf-8")),
                ("wrap-viewport", fixture.with_name("wrap-viewport.lgo").read_text(encoding="utf-8"), "", ""),
                ("stars", stars, "", ""),
                ("parcel", parcel, balanced["stdin"], balanced["stdout"]),
                ("procedure", changed_body, "", "26\n"))
    if ceildiv_fixture:
        examples += (("ceildiv", ceildiv_fixture.read_text(), "", "256\n16\n"),)
    if bcd_fixture:
        examples += (("bcd_decode", bcd_fixture.read_text(), "", "1439\n"),)
    records = {}
    for name, source, stdin, expected in examples:
        if name != "original":
            field.fill(source)
            expect(link).to_have_text("Download last successful export")
        native = compile_native(source, work, compiler)
        assert native.returncode == 0, native.stderr
        interpreted = subprocess.run([oracle, "lesson.lgo"], cwd=work, input=stdin, capture_output=True,
                                     text=True, check=True, timeout=15)
        assert (interpreted.stdout, interpreted.stderr) == (expected, "")
        compile_button.click()
        expect(status).to_have_text("Compiled lesson.lgo.", timeout=30000)
        expect(link).to_have_text("Download lesson.mjs")
        dest = work / name / "lesson.mjs"
        dest.parent.mkdir()
        download_module(page, dest)
        code = dest.read_bytes()
        assert code == (work / "native.mjs").read_bytes(), f"{name}: browser and native exports differ"
        records[name] = {"sha256": hashlib.sha256(code).hexdigest(), "stdin": stdin, "stdout": expected}
        if name in drawings:
            records[name]["drawing"] = drawings[name]
    assert len({r["sha256"] for r in records.values()}) == len(examples)
    invalid = changed_body.replace("output sum 2 :n", "unknown.operation :n")
    native_error = compile_native(invalid, work, compiler)
    assert native_error.returncode != 0 and "lesson.lgo:2:3:" in native_error.stderr
    field.fill(invalid)
    compile_button.click()
    diagnostic = native_error.stderr.strip()
    expect(status).to_have_text(diagnostic, timeout=30000)
    expect(link).to_have_text("Download last successful export")
    download_module(page, work / "after-error.mjs")
    assert (work / "after-error.mjs").read_bytes() == (work / examples[-1][0] / "lesson.mjs").read_bytes()
    assert not outside and not page_errors, (outside, page_errors)
    context.close()
    return records, diagnostic


def execute_disconnected(browser, work, records, probe_origin):
    for name, result in records.items():
        directory = work / name
        # The only executable Logo artifact in this fresh directory is the download.
        (directory / "index.html").write_text(
            '<!doctype html><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" '
            f'content="{APPLICATION_CSP}"><output></output><script type="module" src="host.mjs"></script>',
            encoding="utf-8")
        (directory / "host.mjs").write_text(HOST % json.dumps(list(result["stdin"].encode("utf-8"))),
                                            encoding="utf-8")
        local_files = {p.as_uri() for p in directory.iterdir()}
        assert {p.name for p in directory.iterdir()} == {"index.html", "host.mjs", "lesson.mjs"}

        context = browser.new_context(service_workers="block")
        # Exercise the network itself: file pages can report navigator.onLine
        # even when Chromium refuses all network connections.
        probe = context.new_page()
        assert probe.goto(probe_origin + "/online.txt").status == 200
        context.set_offline(True)
        try:
            probe.goto(probe_origin + "/offline.txt")
        except PlaywrightError as error:
            assert "ERR_INTERNET_DISCONNECTED" in str(error), str(error)
        else:
            raise AssertionError("Offline Chromium reached the loopback server")
        probe.close()
        requested = []
        context.on("request", lambda request: requested.append(request.url))
        page = context.new_page()
        page.goto((directory / "index.html").as_uri())
        for attempt in range(2):
            if attempt:
                page.reload()
            output = page.locator("output:not(:empty)")
            output.wait_for(state="attached", timeout=10000)
            expected = {"stdout": result["stdout"], "status": 0, "diagnostics": []}
            if "drawing" in result:
                expected["drawing"] = result["drawing"]
            actual = json.loads(output.text_content())
            assert actual == expected, (name, actual, expected)
        assert set(requested) == local_files, requested
        context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", type=Path, help="Chromium executable (default: Playwright Chromium)")
    parser.add_argument("--compiler", type=Path, default=ROOT / "build-host/logoc")
    parser.add_argument("--oracle", type=Path, default=ROOT / "build-host/logo")
    parser.add_argument("--site", type=Path, default=ROOT / "build-logoc-wasm/browser-export",
                        help="directory staged by the logo-browser-export target")
    parser.add_argument("--ceildiv-fixture", type=Path, help="batching fixture for a CrispLib-enabled compiler")
    parser.add_argument("--bcd-fixture", type=Path, help="clock fixture for a CrispLib-enabled compiler")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="CrispLogo edited exports ü ") as tmp, sync_playwright() as pw:
        work = Path(tmp)
        staging = work / "relocated editor"
        shutil.copytree(args.site, staging)
        required = {"index.html", "app.mjs", "styles.css", *("runtime/" + name for name in RUNTIME_FILES)}
        staged_files = {p.relative_to(staging).as_posix() for p in staging.rglob("*") if p.is_file()}
        assert required <= staged_files, f"Missing editor assets: {required - staged_files}"
        with serve_compiler(staging) as (origin, requests):
            browser = pw.chromium.launch(executable_path=args.browser)
            version = browser.version
            records, diagnostic = edit_and_download(browser, origin, work, args.compiler.resolve(),
                                                     args.oracle.resolve(), args.ceildiv_fixture,
                                                     args.bcd_fixture)
            browser.close()
        successful = {path for path, status in requests if status == 200}
        assert successful.issuperset("/runtime/" + file for file in RUNTIME_FILES), requests
        wasm_reads = requests.count(("/runtime/logoc.wasm", 200))
        assert wasm_reads >= 1, requests
        shutil.rmtree(staging)
        (work / "lesson.lgo").unlink()
        (work / "native.mjs").unlink()
        (work / "after-error.mjs").unlink()
        # Chromium's opt-in grants the local HTML host permission to import its
        # two sibling modules. The network is offline and the compiler server is gone.
        browser = pw.chromium.launch(executable_path=args.browser, args=["--allow-file-access-from-files"])
        with tempfile.TemporaryDirectory(prefix="logo-connectivity-") as probe_dir:
            probe = Path(probe_dir)
            (probe / "online.txt").write_text("online", encoding="ascii")
            (probe / "offline.txt").write_text("reachable only when online", encoding="ascii")
            with serve_compiler(probe) as (origin, requests):
                execute_disconnected(browser, work, records, origin)
            assert requests.count(("/online.txt", 200)) == len(records)
            assert not any(path == "/offline.txt" for path, _ in requests)
        browser.close()
        print(json.dumps({"browser": version, "exports": records, "diagnostic": diagnostic,
                          "retainedAfterFailedEdit": True, "compilerWasmRequests": wasm_reads,
                          "offlineLoadsPerExport": 2, "offlineNetworkRequests": 0,
                          "rejectedConnectivityProbes": len(records)}, indent=2))


if __name__ == "__main__":
    main()
