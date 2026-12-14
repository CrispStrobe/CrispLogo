#!/usr/bin/env python3
"""Verify preserved PR #113 originals, retaining explicit unexecuted gaps."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
REPO = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('/tmp/crisplogo-03e0374778c6')
HEAD = 'e84cfffcc8bee771185268044e9db4dbe63d7f97'
LOCAL = '1da1ba1ee613f0601ed4ce280f9b6dbbf2c6b2ca'
TREE = '37aba34a579cfa7e6ca0593e7176b564b3cd586e'
ACK = '9314c7160650612a94a2ef047fa7de18faf96174'
PACK = '0.6.1'
PACK_ARCHIVE = '67b42b0f7b1151ef65936c572721d9c8b9358fe3ef4592053cbe106125a03966'
PACK_MANIFEST = '3165971c11cc11074bc7c68db43978ad981bf5d6e400a19de6e99c1dbb53da55'


def read(path):
    return json.loads(path.read_bytes())


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source(path):
    return subprocess.check_output(['git', '-C', str(REPO), 'show', LOCAL + ':' + path])


def latest(group, kind):
    directory = ROOT / group
    paths = list(directory.glob('github-' + kind + '*.json'))
    selected = max(paths, key=lambda path: path.stat().st_mtime_ns)
    return selected, read(selected)


def normalized(rows):
    # Native Windows stdout/stderr can use CRLF; inputs and all other fields
    # remain exact, including the deliberate CRLF live-input exchanges.
    return [{key: value.replace('\r\n', '\n') if key in ('stdout', 'stderr') else value
             for key, value in row.items()} for row in rows]


head_commit = read(ROOT / 'implementation-commit.json')
assert head_commit['sha'] == HEAD and head_commit['commit']['tree']['sha'] == TREE
local_tree = subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', LOCAL + '^{tree}']).decode().strip()
assert local_tree == TREE
workflow = source('.github/workflows/toolchain-compatibility.yml').decode()
assert all(value in workflow for value in (ACK, PACK_ARCHIVE, PACK_MANIFEST, "PACK_VERSION: '0.6.1'"))
desktop_workflow = source('.github/workflows/compiler-desktop.yml').decode()
assert 'fail-fast: false' in desktop_workflow
result = {
    'observed_at_utc': datetime.now(timezone.utc).isoformat(),
    'head': HEAD, 'tested_local_commit': LOCAL, 'tree': TREE, 'same_tree_verified': True,
    'scope': 'PR #113 executions only; queued or missing cells are gaps, not passing results',
    'pins': {'ack_revision': ACK, 'crispllvm_version': PACK,
             'crispllvm_archive_sha256': PACK_ARCHIVE, 'crispllvm_manifest_sha256': PACK_MANIFEST},
    'qualification_shape': {'crispllvm_outcomes': 51, 'native_wasi_comparisons': 50,
                            'compile_refusals': 1, 'new_shared_fixtures': 3, 'row_boundaries': 12,
                            'ack_em22_cases': 6, 'ack_em44_cases': 2, 'ack_i386_cases': 2,
                            'desktop_hosts': 6, 'desktop_programs_per_build': 4,
                            'desktop_application_observations_per_build': 9},
    'source_sha256': {path: sha(source(path)) for path in (
        '.github/workflows/toolchain-compatibility.yml', '.github/workflows/compiler-desktop.yml',
        'scripts/qualify_crispllvm.mjs', 'scripts/qualify_compact_ack.py',
        'scripts/qualify_compact_em22.py', 'scripts/qualify_desktop_applications.py',
        'scripts/qualify_desktop_driver.py', 'tests/fixtures/compiler/pfs-rows-boundaries.json')},
    'workflows': {}, 'pending_jobs': [], 'unsuccessful_jobs': [],
}
metadata = {}
for group in ('toolchains', 'desktop'):
    records = {kind: latest(group, kind) for kind in ('run', 'jobs', 'artifacts')}
    run, jobs, artifacts = (records[kind][1] for kind in ('run', 'jobs', 'artifacts'))
    assert run['head_sha'] == HEAD
    assert jobs['total_count'] == len(jobs['jobs'])
    assert artifacts['total_count'] == len(artifacts['artifacts'])
    metadata[group] = {row['id']: row for row in artifacts['artifacts']}
    result['workflows'][group] = {'id': run['id'], 'url': run['html_url'],
        'status': run['status'], 'conclusion': run['conclusion'],
        'metadata_files': {kind: str(pair[0].relative_to(ROOT)) for kind, pair in records.items()},
        'jobs': [{key: job.get(key) for key in ('id', 'name', 'status', 'conclusion', 'runner_name', 'labels')}
                 for job in jobs['jobs']]}
    for job in result['workflows'][group]['jobs']:
        if job['status'] != 'completed':
            result['pending_jobs'].append({'group': group, **job})
        elif job['conclusion'] != 'success':
            result['unsuccessful_jobs'].append({'group': group, **job})

inventory = read(ROOT / 'artifact-inventory.json')
result['artifacts'] = {}
for group, artifacts in inventory.items():
    result['artifacts'][group] = []
    for artifact in artifacts:
        expected = metadata[group][artifact['id']]
        archive = ROOT / artifact['archive_path']
        data = archive.read_bytes()
        assert len(data) == artifact['bytes'] == expected['size_in_bytes']
        assert 'sha256:' + sha(data) == expected['digest']
        for member in artifact['members']:
            content = (ROOT / group / artifact['name'] / member['name']).read_bytes()
            assert len(content) == member['bytes'] and sha(content) == member['sha256']
        result['artifacts'][group].append({key: artifact[key] for key in ('id', 'name', 'bytes', 'sha256')})

desktop_root = ROOT / 'desktop'
producer_path = desktop_root / 'desktop-generated-c99/manifest.json'
producer = read(producer_path)
expected_sources = {'hello': source('examples/portable/hello.lgo'), 'parcel': source('logo/games/parcel'),
                    'squares': source('examples/compiler/squares.lgo'),
                    'runtime-error': b'print "before\nprint 1 / 0\nprint "after\n'}
assert set(producer['programs']) == set(expected_sources)
for name, program in producer['programs'].items():
    assert program['source_sha256'] == sha(expected_sources[name])
    assert program['c_sha256'] == sha((producer_path.parent / (name + '.c')).read_bytes())
baseline = normalized(read(desktop_root / 'desktop-linux-receipts/applications/report.json')['observations'])
desktop = {'hosts': {}, 'application_observations': 0, 'driver_observations': 0, 'abi_binaries': 0,
           'scope': 'Existing hello, squares, runtime-error, and parcel corpus; new UTF-8/row fixtures run in other qualification routes'}
for folder in sorted(desktop_root.glob('*receipts')):
    abi, driver = read(folder / 'abi.json'), read(folder / 'driver/report.json')
    assert (folder / 'source.txt').read_text().strip() == HEAD and driver['passed'] is True
    assert driver['compiler_sha256'] == abi['binaries'][0]['sha256']
    groups = ['applications'] if abi['target'] == 'linux-x86_64' else ['native', 'transferred']
    count = 0
    for group in groups:
        app = read(folder / group / 'report.json')
        manifest_path = producer_path if group == 'applications' else folder / group / 'manifest.json'
        manifest = read(manifest_path)
        assert app['manifest_sha256'] == sha(manifest_path.read_bytes())
        assert app['compiler_sha256'] == manifest['compiler_sha256']
        assert manifest['programs'] == producer['programs']
        assert len(app['observations']) == 9 and normalized(app['observations']) == baseline
        for program in app['programs'].values():
            suffix = group + '/' + program['binary'].replace('\\', '/')
            matching = [binary for binary in abi['binaries'] if binary['path'].replace('\\', '/').endswith(suffix)]
            assert len(matching) == 1 and matching[0]['sha256'] == program['binary_sha256']
        count += len(app['observations'])
    host = {'system': abi['host']['system'], 'machine': abi['host']['machine'],
            'application_observations': count, 'driver_observations': len(driver['runs']),
            'abi_binaries': len(abi['binaries']), 'compiler_sha256': driver['compiler_sha256'],
            'binary_architectures': sorted({arch for binary in abi['binaries'] for arch in binary['architectures']})}
    if abi['target'] == 'macos-arm64':
        assert abi['host']['hardware_arm64'] == '1' and abi['host']['proc_translated'] == '0'
        host['native_hardware_verified'] = True
    desktop['hosts'][abi['target']] = host
    for key in ('application_observations', 'driver_observations', 'abi_binaries'):
        desktop[key] += host[key]
desktop['missing_hosts'] = sorted(set(('linux-x86_64', 'linux-arm64', 'macos-arm64', 'macos-x86_64', 'windows-x64', 'windows-arm64')) - set(desktop['hosts']))
result['desktop'] = desktop

toolchain_root = ROOT / 'toolchains'
source_commits = {HEAD: TREE}
for path in toolchain_root.glob('*commit*.json'):
    commit = read(path)
    source_commits[commit['sha']] = commit['commit']['tree']['sha']
for path in toolchain_root.glob('crisplogo-crispllvm-*/crispllvm.json'):
    llvm = read(path)
    assert llvm['pass'] and llvm['passed'] == llvm['total'] == len(llvm['results']) == 51
    assert source_commits[llvm['sourceRevision']] == TREE
    assert (path.parent / 'crisplogo-revision.txt').read_text().strip() == llvm['sourceRevision']
    assert llvm['qualificationSha256'] == sha(source('scripts/qualify_crispllvm.mjs'))
    assert llvm['package'] == PACK and llvm['manifestSha256'] == PACK_MANIFEST
    compared = [case for case in llvm['results'] if 'wasm' in case]
    assert len(compared) == 50 and all(case['native'] == case['wasm'] for case in compared)
    assert all(case['pass'] for case in llvm['results'])
    named = {case['name']: case for case in llvm['results']}
    for name in ('pfs-script', 'utf8-word', 'pfs-rows'):
        case = named[name]
        assert case['sourceSha256'] == sha(source('tests/fixtures/compiler/' + name + '.lgo'))
        assert case['native']['stdout'].encode('latin1') == source('tests/fixtures/compiler/' + name + '.stdout')
    helpers = source('tests/fixtures/compiler/pfs-rows.lgo').decode().split('\n; Qualification vectors\n', 1)[0]
    boundaries = json.loads(source('tests/fixtures/compiler/pfs-rows-boundaries.json'))
    assert len(boundaries) == 12
    for boundary in boundaries:
        case = named[boundary['name']]
        assert case['sourceSha256'] == sha((helpers + '\n' + boundary['tail']).encode())
        diagnostic = boundary.get('diagnostic')
        stderr = (f"{boundary['name']}.lgo:{diagnostic['line']}:{diagnostic['column']}: {diagnostic['cause']}\n" if diagnostic else '')
        assert case['native'] == {'stdout': boundary['stdout'], 'stderr': stderr, 'exitCode': boundary['status']}
        assert case['stdinSha256'] == sha(boundary['stdin'].encode())
    refusal = named['dynamic-run-refused']
    assert refusal['previousOutputPreserved'] and refusal['compiler']['exitCode'] == 1
    result['crispllvm'] = {key: value for key, value in llvm.items() if key != 'results'}
    result['crispllvm'].update(native_wasi_exact_comparisons=50, new_fixture_byte_comparisons=3,
                              row_boundaries_verified=12, compile_refusals=1)
for path in toolchain_root.glob('crisplogo-ack-*/ack-em22.json'):
    folder = path.parent
    em22, em44 = read(path), read(folder / 'ack-em44-i386.json')
    revision = (folder / 'crisplogo-revision.txt').read_text().strip()
    assert source_commits[revision] == TREE
    assert (folder / 'ack-revision.txt').read_text().strip() == ACK
    assert len(em22['cases']) == 6 and len(em44['cases']) == 2
    assert em22['mixed_model_rejection']['image_created'] is False
    assert em44['startup_control']['runtime_omitted']['image_created'] is False
    for name, digest in em44['compiler_source_sha256'].items():
        assert sha(source(name)) == digest
    assert em22['sha256']['logoc'] == em44['sha256']['logoc']
    assert all(case['verified_together_without_traps'] for case in em22['cases'].values())
    result['ack'] = {'source_revision': revision, 'supplier_revision': ACK,
                     'em22_cases': list(em22['cases']), 'em44_cases': list(em44['cases']),
                     'i386_cases': list(em44['cases']), 'i386_runner': em44['i386_runner'],
                     'mixed_model_rejection': em22['mixed_model_rejection'],
                     'startup_control': em44['startup_control'], 'em22_abi': em22['abi']}
result['missing_toolchain_receipts'] = [name for name in ('crispllvm', 'ack') if name not in result]
result['verified_artifact_count'] = sum(len(items) for items in result['artifacts'].values())
result['collection_complete'] = (not result['pending_jobs'] and not result['unsuccessful_jobs']
    and not desktop['missing_hosts'] and not result['missing_toolchain_receipts']
    and all(run['conclusion'] == 'success' for run in result['workflows'].values()))
result['result'] = 'complete' if result['collection_complete'] else 'available receipts verified; explicit gaps remain'
(ROOT / 'verification.json').write_text(json.dumps(result, indent=2) + '\n')
summary = ['# PR 113 hosted qualification collection', '',
           '**' + result['result'] + '.** Observed ' + result['observed_at_utc'] + '.', '',
           'Published head `' + HEAD + '` and tested local commit `' + LOCAL + '` share tree `' + TREE + '`. Toolchain source commits are checked against the same tree before their receipts are accepted.', '',
           '## Preserved results', '',
           '| Route | Verified results |', '| --- | --- |',
           f"| Desktop | {len(desktop['hosts'])}/6 hosts; {desktop['application_observations']} application observations; {desktop['driver_observations']} driver observations; {desktop['abi_binaries']} ABI binaries |"]
if 'crispllvm' in result:
    summary.append('| Released CrispLLVM | 51/51 outcomes; 50 exact native/WASI comparisons; three raw-byte fixtures and 12 row boundaries; one refusal preserving previous output |')
if 'ack' in result:
    summary.append('| ACK | Six EM22 cases; two EM44 and two i386 executions; mixed-model and omitted-startup rejection controls |')
summary.extend(['', 'Desktop qualification covers the existing four-program corpus. Its stdout/stderr comparisons allow platform CRLF differences; inputs and all other observation fields remain exact. The new UTF-8/row fixtures are directly covered by the released CrispLLVM receipt.', '',
                '## Remaining cells', ''])
if result['pending_jobs'] or result['unsuccessful_jobs']:
    summary.extend(['| Job | Observed state | Runner labels |', '| --- | --- | --- |'])
    for job in result['pending_jobs'] + result['unsuccessful_jobs']:
        summary.append('| ' + job['name'] + ' | ' + (job['conclusion'] or job['status']) + ' | ' + ', '.join(job['labels']) + ' |')
    summary.extend(['', 'These observations remain explicit qualification gaps; completed receipts are preserved independently. No rerun or cancellation was requested.'])
else:
    summary.append('None. Both workflow runs and every required job completed successfully.')
summary.extend(['', '## Original artifact identities', '',
                '| Original archive | Bytes | SHA-256 |', '| --- | ---: | --- |'])
for group, artifacts in inventory.items():
    for artifact in artifacts:
        summary.append(f"| `{artifact['archive_path']}` | {artifact['bytes']} | `{artifact['sha256']}` |")
summary.extend(['', f"{result['verified_artifact_count']} original ZIPs are retained. GitHub sizes and SHA-256 digests were verified before extraction; exact extracted member hashes are in artifact-inventory.json. Raw run, jobs, and artifact API metadata are retained for each observation. verification.json records the metadata files used for this assessment.", '',
                '## Supplier pins', '',
                '- CrispLLVM release: `' + PACK + '`.',
                '- CrispLLVM archive SHA-256: `' + PACK_ARCHIVE + '`.',
                '- CrispLLVM manifest SHA-256: `' + PACK_MANIFEST + '`.',
                '- ACK revision: `' + ACK + '`.', '',
                'Verification uses the tested Git tree and preserved originals. It performs no remote mutation or root source edit.', ''])
(ROOT / 'collection.md').write_text('\n'.join(summary))
print(json.dumps({key: result[key] for key in ('result', 'verified_artifact_count', 'pending_jobs',
                 'unsuccessful_jobs', 'missing_toolchain_receipts')}, indent=2))
print('Desktop:', len(desktop['hosts']), 'hosts;', desktop['application_observations'],
      'application observations;', desktop['driver_observations'], 'driver observations;',
      desktop['abi_binaries'], 'ABI binaries')
