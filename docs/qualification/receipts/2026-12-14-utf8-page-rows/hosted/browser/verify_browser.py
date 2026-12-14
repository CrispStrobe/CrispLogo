#!/usr/bin/env python3
"""Verify preserved PR #113 browser artifacts against the observed run and source."""
import gzip
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parent
HEAD = "e84cfffcc8bee771185268044e9db4dbe63d7f97"
TREE = "37aba34a579cfa7e6ca0593e7176b564b3cd586e"
REPO = Path("/tmp/crisplogo-03e0374778c6")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


run, jobs = read(ROOT / "github-run.json"), read(ROOT / "github-jobs.json")["jobs"]
assert run["head_sha"] == HEAD and run["head_commit"]["tree_id"] == TREE
assert (run["status"], run["conclusion"]) == ("completed", "success")
assert len(jobs) == 1 and jobs[0]["conclusion"] == "success" and jobs[0]["runner_id"] > 0
assert all(step["conclusion"] == "success" for step in jobs[0]["steps"])
result = {"runId": run["id"], "jobId": jobs[0]["id"], "url": run["html_url"],
          "head": HEAD, "tree": TREE, "runnerId": jobs[0]["runner_id"],
          "runnerLabels": jobs[0]["labels"], "scope": "PR #113 browser run on Linux only; no native Safari/mobile claim"}

artifacts = read(ROOT / "github-artifacts.json")["artifacts"]
assert len(artifacts) == 1
artifact = artifacts[0]
assert artifact["name"] == "pico-logo-browser-" + HEAD and not artifact["expired"]
archive = ROOT / (artifact["name"] + ".zip")
data = archive.read_bytes()
assert len(data) == artifact["size_in_bytes"] and "sha256:" + sha(data) == artifact["digest"]
members = []
base = ROOT / artifact["name"]
with zipfile.ZipFile(archive) as zipped:
    assert len(zipped.infolist()) < 512
    assert sum(item.file_size for item in zipped.infolist()) < 256 * 1024 * 1024
    for item in zipped.infolist():
        path = PurePosixPath(item.filename)
        assert not path.is_absolute() and ".." not in path.parts and "\\" not in item.filename
        if item.is_dir():
            continue
        assert stat.S_IFMT(item.external_attr >> 16) in (0, stat.S_IFREG)
        content = zipped.read(item)
        destination = base / str(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            assert destination.read_bytes() == content
        else:
            destination.write_bytes(content)
        members.append({"name": item.filename, "bytes": len(content), "sha256": sha(content)})
result["artifact"] = {"id": artifact["id"], "name": artifact["name"], "bytes": len(data),
                      "sha256": sha(data), "githubDigestMatches": True, "members": members}

reports = base / "dist/browser-evidence"
engines, previous = {}, None
for engine in ("chromium", "firefox", "webkit"):
    compiler, javascript, compiled = [read(reports / (kind + "-" + engine + ".json"))
                                    for kind in ("compiler", "javascript", "compiled")]
    compiler_hashes = {k: v for k, v in compiler.items() if k.endswith("Sha256")}
    hashes = [compiler_hashes, javascript["moduleSHA256"], compiled["modules"]]
    if previous is not None:
        assert hashes == previous, engine + " module hashes differ"
    previous = hashes
    assert compiler["version"] == javascript["version"] == compiled["version"]
    assert len(compiler_hashes) == 44 and len(compiler["literalDiagnostics"]) == 10
    assert compiler["blockedWithoutWasmPermission"]
    assert all(key in compiler_hashes for key in ("pfsScriptC99Sha256", "utf8WordC99Sha256", "pfsRowsC99Sha256"))
    assert len(compiled["modules"]) == 45
    expected_new = ["pfs-script", "utf8-word", "pfs-rows"] + [
        x["name"] for x in read(REPO / "tests/fixtures/compiler/pfs-rows-boundaries.json")]
    assert all(name in compiled["modules"] for name in expected_new)
    drawing = javascript["drawings"]["startup-drawing"]
    assert (drawing["events"], drawing["strokes"], drawing["penUpMoves"]) == (687, 145, 39)
    assert drawing["maximumDelta"] <= drawing["tolerance"] and drawing["geometryDelta"] <= drawing["tolerance"]
    assert javascript["startupStopped"] == {"status": "AbortError", "strokes": 1,
                                            "freshWorker": True, "restarted": {"status": 0, "events": 687}}
    engines[engine] = {"version": compiler["version"], "compilerOutputs": len(compiler_hashes),
                       "literalDiagnostics": len(compiler["literalDiagnostics"]),
                       "javascriptModules": len(javascript["moduleSHA256"]),
                       "compiledWasmModules": len(compiled["modules"]),
                       "newCompiledModules": expected_new,
                       "startupDrawing": drawing, "startupStopped": javascript["startupStopped"]}
result["engines"] = engines
result["allThreeEngineModuleHashesAgree"] = True

raw = gzip.decompress((ROOT / "job.log.gz").read_bytes()).decode("utf-8")
clean = re.sub(r"^\d{4}-\d\d-\d\dT\S+Z ", "", raw, flags=re.M)
clean = re.sub(r"\x1b\[[0-9;]*m", "", clean)
totals = [int(x) for x in re.findall(r"(?:ℹ|#) tests (\d+)", clean)]
passes = [int(x) for x in re.findall(r"(?:ℹ|#) pass (\d+)", clean)]
failures = [int(x) for x in re.findall(r"(?:ℹ|#) fail (\d+)", clean)]
assert totals == passes == [68, 51, 51] and failures == [0, 0, 0], (totals, passes, failures)
result["nodeSuites"] = {"testCounts": totals, "passCounts": passes, "failureCounts": failures,
                        "order": ["interpreter API/worker", "compiler source build", "compiler relocated package"]}
apps = re.findall(r"^([-a-z0-9]+): passed, \d+ bytes, sha256 [0-9a-f]{64}", clean, flags=re.M)
assert len(apps) == len(set(apps)) == 54, apps
result["standaloneWasm"] = {"passed": len(apps), "applications": apps}
offline = []
decoder = json.JSONDecoder()
for match in re.finditer(r"^\{", clean, flags=re.M):
    try:
        parsed, _ = decoder.raw_decode(clean[match.start():])
    except json.JSONDecodeError:
        continue
    if isinstance(parsed, dict) and "exports" in parsed and "offlineLoadsPerExport" in parsed:
        offline.append(parsed)
assert len(offline) == 1, len(offline)
offline = offline[0]
assert len(offline["exports"]) == 22 and offline["offlineLoadsPerExport"] == 2
assert offline["offlineNetworkRequests"] == 0 and offline["rejectedConnectivityProbes"] == 22
(ROOT / "offline-export-from-log.json").write_text(json.dumps({"report": offline}, indent=2) + "\n")
result["offline"] = {k: v for k, v in offline.items() if k != "exports"}
result["offline"]["exportCount"] = len(offline["exports"])
harness = read(reports / "browser.json")
assert harness["passed"] == harness["expectedScenarios"] == 13
assert harness["failed"] == 0 and harness["externalRequests"] == []
result["interpreterHarness"] = {"passed": 13, "failed": 0, "externalRequests": 0}

packages = {}
receipt_dir = ROOT / "package-receipts"
receipt_dir.mkdir(exist_ok=True)
for name, build_path, product in (("logoc-browser.tar.gz", "compiler/build.json", "compiler"),
                                  ("pico-logo-browser.tar.gz", "runtime/build.json", "interpreter")):
    package = base / "dist" / name
    with tarfile.open(package) as tar:
        manifest_bytes = tar.extractfile("manifest.json").read()
        build_bytes = tar.extractfile(build_path).read()
        manifest, build = json.loads(manifest_bytes), json.loads(build_bytes)
        assert manifest["source"]["revision"] == build["source"]["revision"] == HEAD
        assert manifest["source"]["tree"] == build["source"]["tree"] == TREE
        assert manifest["source"]["dirty"] is False and build["source"]["dirty"] is False
        assert set(tar.getnames()) == set(manifest["files"]) | {"manifest.json"}
        for path, spec in manifest["files"].items():
            member = tar.getmember(path)
            assert member.isfile() and member.mode == int(spec["mode"], 8)
            content = tar.extractfile(member).read()
            assert len(content) == spec["size"] and sha(content) == spec["sha256"]
        if product == "compiler":
            assert " 4.0.23 " in build["emccVersion"] and manifest["compilerBuild"]["sha256"] == sha(build_bytes)
        else:
            assert build["toolchain"]["version"] == "4.0.23" and manifest["runtimeBuild"]["sha256"] == sha(build_bytes)
        for suffix, content in (("manifest", manifest_bytes), ("build", build_bytes)):
            (receipt_dir / (product + "-" + suffix + ".json")).write_bytes(content)
        packages[name] = {"bytes": package.stat().st_size, "sha256": sha(package.read_bytes()),
                          "members": len(tar.getmembers()), "receiptSha256": sha(build_bytes),
                          "source": manifest["source"], "emcc": "4.0.23", "allManifestFilesVerified": True}
result["packages"] = packages
result["result"] = "passed"
(ROOT / "verification.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps({"result": "passed", "runId": run["id"], "nodeSuites": totals, "standaloneWasm": len(apps),
                  "engineCounts": {k: {n: v[n] for n in ("version", "compilerOutputs", "literalDiagnostics", "compiledWasmModules")}
                                   for k, v in engines.items()}, "packages": packages}, indent=2))
