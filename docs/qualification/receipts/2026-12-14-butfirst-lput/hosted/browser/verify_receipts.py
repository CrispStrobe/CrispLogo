#!/usr/bin/env python3
"""Verify preserved browser receipts without rerunning browser/application suites."""
import gzip
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import tarfile
from zipfile import ZipFile

BASE = Path(__file__).resolve().parent
REPO = BASE.parents[5]
REVISION = "776033a4dc3819e582b6a195d8eb2c4d3ed1b055"
TREE = "199c2a2388a3da6d4faafec7f3b9875bc63dd3af"
ARCHIVE = BASE / ("pico-logo-browser-" + REVISION + ".zip")
EXTRACTED = ARCHIVE.with_suffix("")
REPORTS = EXTRACTED / "dist/browser-evidence"
sha = lambda data: hashlib.sha256(data).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def source(path):
    return subprocess.check_output(["git", "show", TREE + ":" + path], cwd=REPO)


def tar_payload(path):
    with tarfile.open(path) as archive:
        members = archive.getmembers()
        assert len({item.name for item in members}) == len(members)
        assert all(item.isfile() and item.mode == 0o644 and not PurePosixPath(item.name).is_absolute()
                   and ".." not in PurePosixPath(item.name).parts for item in members)
        return {item.name: archive.extractfile(item).read() for item in members}


def manifest_payload(payload):
    manifest = json.loads(payload["manifest.json"])
    assert set(manifest["files"]) == set(payload) - {"manifest.json"}
    for path, record in manifest["files"].items():
        assert record == {"mode": "0644", "sha256": sha(payload[path]), "size": len(payload[path])}, path
    return manifest


def verify_reports(report):
    engines = {"chromium": "151.0.7922.34", "firefox": "153.0", "webkit": "26.5"}
    compiler_source = source("tests/test_browser_compiler.mjs").decode()
    hash_keys = re.findall(r"result: '([^']+)'", compiler_source.split("const failures")[0])
    assert len(hash_keys) == len(set(hash_keys)) == 37
    refusals = {
        "page-overflow.lgo": 'page-overflow.lgo:2:9: quoted bar word exceeds compiler literal capacity ("|' + 'x' * 241 + '|)',
        "page-arena.lgo": 'page-arena.lgo:18:7: compiler quoted bar word storage exhausted ("|' + 'z' * 128 + '|)',
        "page-compact.lgo": "page-compact.lgo:1:7: quoted bar word is outside the compact C89 profile",
        "page-javascript.lgo": "page-javascript.lgo:1:7: quoted bar word is outside the JavaScript profile",
        "lput-javascript.lgo": "lput-javascript.lgo:1:7: LpUt is outside the JavaScript profile",
        "lput-compact.lgo": "lput-compact.lgo:1:7: LpUt is outside the compact C89 profile",
    }
    common = None
    for engine, version in engines.items():
        data = load(REPORTS / ("compiler-" + engine + ".json"))
        assert data["engine"] == engine and data["version"] == version
        hashes = {key: value for key, value in data.items() if key.endswith("Sha256")}
        assert set(hashes) == set(hash_keys)
        assert all(re.fullmatch(r"[0-9a-f]{64}", value) for value in hashes.values())
        assert data["literalDiagnostics"] == refusals
        assert data["blockedWithoutWasmPermission"] is True
        assert data["authoredDiagnostic"] == "edit.lgo:2:1: unsupported or unknown procedure (unknown_command)"
        normalized = {key: value for key, value in data.items() if key not in ("engine", "version")}
        if common is not None:
            assert normalized == common
        common = normalized
    report["compiler_reports"] = {"engines": engines, "hashes_per_engine": len(hash_keys),
                                   "hashes": hashes, "refusals_per_engine": len(refusals),
                                   "exact_cross_engine_identity": True,
                                   "authored_diagnostics": refusals, "wasm_policy_refusal": True}
    local_path = BASE.parent.parent / "local/javascript-chromium.json"
    local = load(local_path)
    compiler_fields = {"butfirstCompiler", "firstCompiler", "fputCompiler", "reverseCompiler", "wrapCompiler"}
    ignored = compiler_fields | {"engine", "version"}
    expected = {name: source("tests/fixtures/compiler/" + name + ".stdout").decode()
                for name in ("startup-butfirst", "startup-sort")}
    assert len(expected["startup-butfirst"].splitlines()) == 44
    assert len(expected["startup-sort"].splitlines()) == 25
    expected["butfirst-bytes"] = "later\nx\xff\n\x80x\xff\n"
    authored_errors = {
        "butfirst-list": ("butfirst-list-failure.lgo", 2, "BuTfIrSt doesn't like [] as input in probe"),
        "butfirst-word": ("butfirst-word-failure.lgo", 2, "bF doesn't like  as input in probe"),
        "butfirst-unset": ("butfirst-unset-failure.lgo", 3, "bF doesn't like  as input in probe"),
    }
    for engine, version in engines.items():
        data = load(REPORTS / ("javascript-" + engine + ".json"))
        assert data["engine"] == engine and data["version"] == version
        assert {k: v for k, v in data.items() if k not in ignored} == {
            k: v for k, v in local.items() if k not in ignored}, engine
        assert all(data[key] == "wasm" and local[key] == "native" for key in compiler_fields)
        assert data["startupButfirst"] == expected["startup-butfirst"]
        assert data["startupSort"] == expected["startup-sort"]
        assert set(data["tailReplays"]) == set(expected)
        for name, text in expected.items():
            assert data["tailReplays"][name] == [{"status": 0, "text": text, "diagnostics": []}] * 2
        assert data["butfirstByteWorker"] == {"status": 0, "text": expected["butfirst-bytes"]}
        for name, (file, line, message) in authored_errors.items():
            assert data["languageFailures"][name] == {
                "status": 1, "text": "", "events": [], "diagnostics": [
                    {"file": file, "line": line, "column": 9, "message": message}]}
        assert data["policy"] == "default-src 'none'; script-src 'self'; worker-src 'self'; connect-src 'none'"
    report["javascript_reports"] = {
        "engines": engines, "local_chromium_reference": local_path.relative_to(REPO).as_posix(),
        "local_reference_sha256": sha(local_path.read_bytes()), "local_browser_version": local["version"],
        "exact_local_comparison_except": sorted(ignored), "compiler_route": "wasm",
        "fixture_transcript_lines": {"startup-butfirst": 44, "startup-sort": 25},
        "transcript_sha256": {name: sha(text.encode()) for name, text in expected.items()},
        "same_module_replays_per_case_per_engine": 2, "byte_worker_and_replays_exact": True,
        "new_authored_failures_per_engine": len(authored_errors),
        "complete_module_hashes_transcripts_drawings_diagnostics_and_lifecycle_match_local": True,
    }
    common = None
    for engine, version in engines.items():
        data = load(REPORTS / ("compiled-" + engine + ".json"))
        assert data["engine"] == engine and data["version"] == version
        assert len(data["modules"]) == 30
        assert not {"pfs-head", "list-lput"} & set(data["modules"])
        assert data["workerLifecycle"]["stopped"] == "AbortError"
        assert data["workerLifecycle"]["retiredDeliveries"] == 4
        assert data["liveInput"]["recovered"] is True and data["liveInput"]["lateReply"] == "ignored"
        normalized = {key: value for key, value in data.items() if key not in ("engine", "version")}
        if common is not None:
            assert normalized == common
        common = normalized
    report["compiled_browser_reports"] = {
        "engines": engines, "module_count": len(common["modules"]), "modules": common["modules"],
        "exact_cross_engine_identity": True, "new_helpers_present": False,
        "coverage_boundary": "The three compiled-browser reports cover 30 established modules; pfs-head and list-lput have hosted standalone-Wasm Node evidence in the job log, not direct three-engine application execution.",
    }
    interpreter = load(REPORTS / "browser.json")
    assert interpreter["status"] == "passed" and interpreter["passed"] == 13
    assert interpreter["failed"] == 0 and interpreter["expectedScenarios"] == 13
    report["interpreter_browser"] = {"passed": 13, "failed": 0}


def main():
    report = {"source": {"revision": REVISION, "tree": TREE, "dirty": False}, "passed": False}
    raw = ARCHIVE.read_bytes()
    assert len(raw) == 516531
    assert sha(raw) == "4a624fcf948b6f77ceddbd408cda2e37cf29d7d6a6652c0e95cf86840de9e194"
    artifacts = load(BASE / "github-artifacts.json")["artifacts"]
    artifact = next(item for item in artifacts if item["id"] == 16728534696)
    assert artifact["name"] == ARCHIVE.stem
    assert artifact["size_in_bytes"] == len(raw) and artifact["digest"] == "sha256:" + sha(raw)
    assert artifact["workflow_run"]["id"] == 49239292759
    assert artifact["workflow_run"]["head_sha"] == REVISION
    report["github_artifact"] = {"id": artifact["id"], "size_in_bytes": len(raw),
                                  "service_digest": artifact["digest"], "service_digest_matches_original_zip": True,
                                  "workflow_run": artifact["workflow_run"]}
    with ZipFile(ARCHIVE) as archive:
        members = archive.infolist()
        assert len(members) == 14 and len({item.filename for item in members}) == 14
        assert set(item.filename for item in members) == {
            path.relative_to(EXTRACTED).as_posix() for path in EXTRACTED.rglob("*") if path.is_file()}
        inventory = {}
        for item in members:
            assert not item.is_dir() and not PurePosixPath(item.filename).is_absolute()
            assert ".." not in PurePosixPath(item.filename).parts
            data = archive.read(item)
            extracted = EXTRACTED / item.filename
            assert stat.S_ISREG(extracted.lstat().st_mode) and not extracted.is_symlink()
            assert data == extracted.read_bytes()
            inventory[item.filename] = {"bytes": len(data), "sha256": sha(data)}
    report["original_zip"] = {"bytes": len(raw), "sha256": sha(raw), "members": inventory,
                              "all_extracted_members_identical": True}
    assert subprocess.check_output(["git", "cat-file", "-t", TREE], cwd=REPO).strip() == b"tree"
    report["source"]["matching_local_source_tree_present"] = True
    report["source"]["remote_commit_tree_lookup"] = "https://api.github.com/repos/CrispStrobe/CrispLogo/git/commits/" + REVISION
    package_path = EXTRACTED / "dist/logoc-browser.tar.gz"
    assert sha(package_path.read_bytes()) == "19fab05c49edfc9691c51568f8c4a8c3ff4e881f1fdaa8ba365fea86311be096"
    package = tar_payload(package_path)
    assert len(package) == 16
    manifest = manifest_payload(package)
    build = json.loads(package["compiler/build.json"])
    identity = {"repository": "https://github.com/CrispStrobe/CrispLogo", "revision": REVISION,
                "tree": TREE, "dirty": False}
    assert manifest["source"] == identity and build["source"] == identity
    assert manifest["compilerBuild"] == {"receipt": "compiler/build.json", "sha256": sha(package["compiler/build.json"]), "source": identity}
    assert build["profiles"] == ["c89", "c99", "js"] and " 4.0.23 " in build["emccVersion"]
    for name, record in build["outputs"].items():
        assert record == {"sha256": sha(package["compiler/" + name]), "size": len(package["compiler/" + name])}
    result = subprocess.run(["python3", str(REPO / "scripts/package_logoc_browser.py"), "verify", str(package_path)],
                            capture_output=True, timeout=30)
    transcript = (b"Command: python3 scripts/package_logoc_browser.py verify " +
                  package_path.relative_to(REPO).as_posix().encode() + b"\n" + result.stdout + result.stderr)
    (BASE / "package-verification.txt").write_bytes(transcript)
    assert result.returncode == 0 and not result.stderr
    report["compiler_package"] = {"bytes": package_path.stat().st_size, "sha256": sha(package_path.read_bytes()),
                                  "members": len(package), "manifest_payload_inventory_exact": True,
                                  "build": build, "package_verifier_exit": result.returncode}
    runtime = load(EXTRACTED / "web/runtime/build.json")
    assert runtime["source"] == {"dirty": False, "revision": REVISION, "tree": TREE}
    runtime_package = tar_payload(EXTRACTED / "dist/pico-logo-browser.tar.gz")
    manifest_payload(runtime_package)
    assert runtime_package["runtime/build.json"] == (EXTRACTED / "web/runtime/build.json").read_bytes()
    for item in runtime["inputs"]:
        assert sha(source(item["path"])) == item["sha256"], item["path"]
    for item in runtime["outputs"]:
        data = runtime_package["runtime/" + item["path"]]
        assert sha(data) == item["sha256"] and len(data) == item["size"]
    report["interpreter_runtime_inventory"] = {"source_inputs_matched": len(runtime["inputs"]),
                                               "outputs_matched": len(runtime["outputs"]),
                                               "package_members": len(runtime_package)}
    verify_reports(report)
    verify_job_log(report)
    report["passed"] = True
    (BASE / "verification.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"passed": True, "archive_members": len(inventory), "compiler_package_members": len(package),
                      "compiler_hashes_per_engine": report["compiler_reports"]["hashes_per_engine"],
                      "offline_exports": report["job_log"]["offline"]["export_count"],
                      "new_c99_helpers_in_compiled_browser_reports": False}, indent=2))


def verify_job_log(report):
    raw = gzip.decompress((BASE / "browser-job.log.gz").read_bytes())
    assert len(raw) == 425542
    assert sha(raw) == "4219b41244375cb4bb9a4e4d8837c60f94365a95206b765fd5a5eac3f55043f3"
    text = "\n".join(re.sub(r"^\d{4}-\d\d-\d\dT[^ ]+ ", "", line) for line in raw.decode().splitlines())
    worker_block = ("ℹ tests 43\nℹ suites 0\nℹ pass 43\nℹ fail 0\n"
                    "ℹ cancelled 0\nℹ skipped 0\nℹ todo 0\n")
    assert text.count(worker_block) == 2
    package_blocks = re.findall(r"Ran 6 tests in [0-9.]+s\n\nOK", text)
    assert len(package_blocks) == 1
    assert ("Artifact " + ARCHIVE.stem + " has been successfully uploaded! Final size is 516531 bytes. "
            "Artifact ID is 16728534696") in text
    workflow = source(".github/workflows/browser.yml").decode()
    pins = {"crisplib-ceildiv": "d5c90cdcff5355a69f3b9c2fd8bc149874656f22",
            "crisplib-bcd-decode": "504dbbd69b1f0a4dc94400414e5323ede0fb11c8",
            "emsdk": "7e1b0f258bba6269d03a505fb448f9eb91aa31ab"}
    for name, revision in pins.items():
        assert revision in workflow
        assert "[command]/usr/bin/git checkout --progress --force " + revision in text
    for setting in ("-DCRISPLIB_CEILDIV_ROOT=", "-DCRISPLIB_BCD_DECODE_ROOT="):
        assert setting in workflow and text.count(setting) >= 3
    assert "[command]/usr/bin/git checkout --progress --force " + REVISION in text
    objects = []
    for match in re.finditer(r"^\{", text, re.M):
        try:
            value, _ = json.JSONDecoder().raw_decode(text[match.start():])
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict) and "exports" in value:
            objects.append(value)
    assert len(objects) == 1
    offline = objects[0]
    names = ["original", "literal", "computed-lists", "startup-int", "startup-abs", "startup-sin",
             "startup-remainder", "startup-while", "startup-before", "startup-first", "startup-reverse",
             "startup-fput", "startup-butfirst", "startup-sort", "stars-random", "wrap-viewport", "stars",
             "parcel", "procedure", "ceildiv", "bcd_decode"]
    assert list(offline["exports"]) == names and len(names) == 21
    assert offline["offlineLoadsPerExport"] == 2 and offline["offlineNetworkRequests"] == 0
    assert offline["rejectedConnectivityProbes"] == 21 and offline["compilerWasmRequests"] == 22
    assert offline["retainedAfterFailedEdit"] is True
    assert offline["diagnostic"] == "lesson.lgo:2:3: unsupported or unknown procedure (unknown.operation)"
    paths = set(subprocess.check_output(["git", "ls-tree", "-r", "--name-only", TREE, "tests/fixtures/compiler"],
                                       cwd=REPO).decode().splitlines())
    fixture_matches = []
    for name, record in offline["exports"].items():
        assert re.fullmatch(r"[0-9a-f]{64}", record["sha256"]), name
        path = "tests/fixtures/compiler/" + name + ".stdout"
        if path in paths:
            assert record["stdout"] == source(path).decode(), name
            fixture_matches.append(name)
    for name, expected in {"original": "42\n", "literal": "48\n", "procedure": "26\n",
                           "ceildiv": "256\n16\n", "bcd_decode": "1439\n"}.items():
        assert offline["exports"][name]["stdout"] == expected
    standalone = {}
    for name, size, digest in (
            ("pfs-head", 59201, "ad4abf023d953ce7aefe16950a2b0b453d0015fe01c7ad01771ee656aa264e30"),
            ("list-lput", 63201, "7ed92ea9bc8f7565fc71891e7d48d02917f6e975ae03cba1916cd466b84fa2bc")):
        line = f"{name}: passed, {size} bytes, sha256 {digest}"
        assert text.splitlines().count(line) == 1
        standalone[name] = {"bytes": size, "sha256": digest, "passed": True}
    assert "python3 tests/test_compiled_wasm.py --compiler build-host/logoc --oracle build-host/logo" in text
    report["job_log"] = {
        "run_id": 49239292759, "job_id": 151481634966,
        "uncompressed_bytes": len(raw), "uncompressed_sha256": sha(raw),
        "worker_suites": [{"tests": 43, "pass": 43, "fail": 0, "skipped": 0}] * 2,
        "compiler_package_tests": 6,
        "provider_and_sdk_pins": pins,
        "pin_provenance": "Published workflow plus original job-log checkout and CMake configuration records; provider pins are not fields in compiler/build.json.",
        "standalone_c99_wasm_node": standalone,
        "offline": {"export_count": len(offline["exports"]),
                    "loads_per_export": offline["offlineLoadsPerExport"],
                    "offline_network_requests": offline["offlineNetworkRequests"],
                    "rejected_connectivity_probes": offline["rejectedConnectivityProbes"],
                    "compiler_wasm_requests": offline["compilerWasmRequests"],
                    "fixture_transcripts_verified": fixture_matches, "record": offline},
    }


if __name__ == "__main__":
    main()
