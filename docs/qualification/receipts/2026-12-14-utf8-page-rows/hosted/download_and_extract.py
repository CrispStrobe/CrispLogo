#!/usr/bin/env python3
"""Preserve connector-issued artifacts after verifying GitHub size and SHA-256."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import sys
import urllib.request
import zipfile

root = Path(__file__).resolve().parent
manifest_path = Path(sys.argv[1])
inventory_path = root / "artifact-inventory.json"
inventory = json.loads(inventory_path.read_text()) if inventory_path.exists() else {}
for transfer in json.loads(manifest_path.read_text()):
    artifact = transfer["artifact"]
    group = transfer["group"]
    assert group in ("toolchains", "desktop")
    assert PurePosixPath(artifact["name"]).name == artifact["name"]
    assert 0 < artifact["size_in_bytes"] < 64 * 1024 * 1024
    directory = root / group
    directory.mkdir(exist_ok=True)
    archive_path = directory / (artifact["name"] + ".zip")
    if archive_path.exists():
        data = archive_path.read_bytes()
    else:
        with urllib.request.urlopen(transfer["file_uri"]["download_url"], timeout=30) as response:
            data = response.read(artifact["size_in_bytes"] + 1)
    digest = hashlib.sha256(data).hexdigest()
    assert len(data) == artifact["size_in_bytes"], "GitHub artifact size differs"
    assert "sha256:" + digest == artifact["digest"], "GitHub artifact digest differs"
    if not archive_path.exists():
        archive_path.write_bytes(data)
    target = directory / artifact["name"]
    members = []
    with zipfile.ZipFile(archive_path) as archive:
        assert len(archive.infolist()) < 512
        assert sum(item.file_size for item in archive.infolist()) < 256 * 1024 * 1024
        for item in archive.infolist():
            path = PurePosixPath(item.filename)
            assert not path.is_absolute() and ".." not in path.parts and "\\" not in item.filename
            if item.is_dir():
                continue
            assert stat.S_IFMT(item.external_attr >> 16) in (0, stat.S_IFREG)
            content = archive.read(item)
            destination = target / str(path)
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists():
                assert destination.read_bytes() == content
            else:
                destination.write_bytes(content)
            members.append({"name": item.filename, "bytes": len(content),
                            "sha256": hashlib.sha256(content).hexdigest()})
    record = {"id": artifact["id"], "name": artifact["name"],
              "archive_path": str(archive_path.relative_to(root)), "bytes": len(data),
              "sha256": digest, "github_size_matches": True, "github_digest_matches": True,
              "verified_before_extraction": True, "members": members}
    group_records = inventory.setdefault(group, [])
    prior = next((row for row in group_records if row["id"] == artifact["id"]), None)
    if prior:
        assert prior == record
    else:
        group_records.append(record)
    inventory_path.write_text(json.dumps(inventory, indent=2) + "\n")
    print(group, artifact["name"], len(data), digest, len(members), "verified members")
manifest_path.unlink()
