# SPDX-License-Identifier: MIT
"""Replay the byte-pinned PLE fixtures in a relocated Pico Logo browser package."""
import argparse
import hashlib
import json
import math
import mimetypes
import platform
import subprocess
import sys
import tarfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.metadata import version
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def expected(program):
    if program["expect"] == "dialect-exclusion":
        return ("error", "", f"<browser>:{program['line']}: {program['diagnostic']}\n")
    if program["expect"] == "greeting":
        return ("ok", "Hello, World!\n", "")
    assert program["expect"] == "pythagorean-triples"
    triples = []
    for c in range(1, 41):
        for b in range(1, c + 1):
            a = math.isqrt(c*c - b*b)
            if 0 < a <= b and a*a + b*b == c*c:
                triples.append(f"{a}, {b}, {c}\n")
    assert len(triples) == 16
    return ("ok", "".join(triples), "")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("repo", "archive", "package", "fixtures", "chromium", "firefox", "report"):
        parser.add_argument("--" + option, type=Path, required=True)
    args = parser.parse_args()
    verifier = args.repo / "scripts/package_browser.py"
    manifests = []
    for package in (args.archive, args.package):
        result = subprocess.run([sys.executable, verifier, "verify", package],
                                check=True, stdout=subprocess.PIPE, text=True)
        manifests.append(json.loads(result.stdout))
    if manifests[0] != manifests[1]:
        raise ValueError("Relocated package manifest differs from archive manifest")
    files = {}
    with tarfile.open(args.archive) as archive:
        for member in archive.getmembers():
            assert member.isfile()
            blob = (args.package / member.name).read_bytes()
            assert blob == archive.extractfile(member).read()
            files["/" + member.name] = blob
    relocated_files = {"/" + path.relative_to(args.package).as_posix()
                       for path in args.package.rglob("*") if path.is_file()}
    assert relocated_files == set(files)
    source = json.loads(files["/manifest.json"])["source"]
    manifest = json.loads((args.fixtures / "manifest.json").read_text())
    assert file_sha(args.fixtures / manifest["license"]["path"]) == manifest["license"]["sha256"]
    report = {
        "source": source,
        "archive": {"bytes": args.archive.stat().st_size, "sha256": file_sha(args.archive)},
        "wasmSha256": sha(files["/runtime/pico-logo.wasm"]),
        "packageFilesVerified": len(files),
        "packageVerifier": {"path": "scripts/package_browser.py", "sha256": file_sha(verifier),
                            "archiveAndDirectoryPassed": True},
        "fixtureRevision": manifest["revision"],
        "platform": platform.system() + " " + platform.machine(),
        "pythonPlaywright": version("playwright"),
        "engines": [],
    }
    served = []

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            key = urlsplit(self.path).path
            if key == "/":
                key = "/index.html"
            if key not in files:
                self.send_error(404)
                return
            served.append(key)
            self.send_response(200)
            self.send_header("Content-Type", mimetypes.guess_type(key)[0] or "application/octet-stream")
            self.send_header("Content-Length", str(len(files[key])))
            self.end_headers()
            self.wfile.write(files[key])

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    origin = "http://127.0.0.1:" + str(server.server_port)
    passed = True
    try:
        with sync_playwright() as api:
            for engine in ("chromium", "firefox"):
                executable = getattr(args, engine)
                browser = getattr(api, engine).launch(executable_path=str(executable), headless=True)
                ctx = browser.new_context(service_workers="block")
                external = []
                def local_only(route):
                    if route.request.url.startswith(origin + "/"):
                        route.continue_()
                    else:
                        external.append(route.request.url)
                        route.abort()
                ctx.route("**/*", local_only)
                page = ctx.new_page()
                served.clear()
                page.goto(origin + "/")
                current = {"engine": engine, "version": browser.version, "executableSha256": file_sha(executable),
                           "programs": []}
                report["engines"].append(current)
                for entry in manifest["programs"]:
                    data = (args.fixtures / entry["path"]).read_bytes()
                    assert sha(data) == entry["sha256"]
                    actual = page.evaluate("""async source => {
                        const {LogoBrowserSession} = await import('./session.mjs');
                        let stdout = '', stderr = '';
                        const session = new LogoBrowserSession({onEvent(e) {
                            if (e.kind === 'stdout') stdout += e.text;
                            if (e.kind === 'stderr') stderr += e.text;
                        }});
                        try {
                            const result = await session.run(source);
                            return {result, stdout, stderr};
                        } finally { session.dispose(); }
                    }""", data.decode("utf8"))
                    status, stdout, stderr = expected(entry)
                    expected_native = 0 if status == "ok" else 1
                    match = (actual["result"]["status"] == status
                             and actual["result"].get("nativeStatus") == expected_native
                             and actual["stdout"] == stdout and actual["stderr"] == stderr)
                    passed &= match
                    current["programs"].append({"path": entry["path"], "sourceSha256": sha(data),
                                                "expected": entry["expect"], "matchedExpectation": match, **actual})
                current["servedFiles"] = sorted(set(served))
                current["externalRequests"] = external
                passed &= not external and "/runtime/pico-logo.wasm" in served
                ctx.close()
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
        args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    raise SystemExit(0 if passed else 1)


if __name__ == "__main__":
    main()
