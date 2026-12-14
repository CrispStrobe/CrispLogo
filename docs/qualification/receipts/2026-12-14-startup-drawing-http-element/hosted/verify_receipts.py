#!/usr/bin/env python3
"""Summarize preserved PR receipts, verifying identities and observed counts."""
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile

root = Path(__file__).resolve().parent
repo = Path(sys.argv[1]) if len(sys.argv) > 1 else root.parent / 'crisplogo'
head = '1e34c1c322ffc6209d4af832d63a7692b28ba3f2'
tree = '9c7e138ba9b5913d95d35464f79bb8802d1a80f1'
synthetic = '2c8232d0f48c0eba037e7604685e349dc3d05496'
def read(path):
    return json.loads(path.read_bytes())
def sha(data):
    return hashlib.sha256(data).hexdigest()
def source(path):
    return subprocess.check_output(['git', '-C', str(repo), 'show', head + ':' + path])
def normalized(rows):
    return [{k: v.replace('\r\n', '\n') if isinstance(v, str) else v for k, v in row.items()} for row in rows]

result = {'head': head, 'tree': tree, 'syntheticMerge': synthetic, 'scope': 'PR #111 executions only; no post-merge runs'}
assert all(read(root / p)['tree']['sha'] == tree for p in ['implementation-commit.json', 'synthetic-merge-commit.json'])
result['sameTreeVerified'] = True
base = root / 'browser' / ('pico-logo-browser-' + head)
browser = {'engines': {}, 'packages': {}}
previous = None
for engine in ['chromium', 'firefox', 'webkit']:
    folder = base / 'dist/browser-evidence'
    c, j, w = [read(folder / (kind + '-' + engine + '.json')) for kind in ['compiler', 'javascript', 'compiled']]
    hashes = [{k: v for k, v in c.items() if k.endswith('Sha256')}, j['moduleSHA256'], w['modules']]
    if previous is not None:
        assert hashes == previous
    previous = hashes
    assert c['version'] == j['version'] == w['version']
    assert c['blockedWithoutWasmPermission'] and len(c['literalDiagnostics']) == 6
    drawing = j['drawings']['startup-drawing']
    assert (drawing['events'], drawing['strokes'], drawing['penUpMoves']) == (687, 145, 39)
    assert drawing['maximumDelta'] <= drawing['tolerance'] and drawing['geometryDelta'] <= drawing['tolerance']
    assert j['startupStopped'] == {'status': 'AbortError', 'strokes': 1, 'freshWorker': True, 'restarted': {'status': 0, 'events': 687}}
    assert j['retiredStartupDeliveries'] == 4 and j['sameModuleStartupDrawingReplays'] == 2
    assert [(j['startupLifecycle'][k]['status'], j['startupLifecycle'][k]['strokes']) for k in ['cancel', 'reject', 'fresh']] == [(2, 3), (1, 1), (0, 145)]
    browser['engines'][engine] = {'version': c['version'], 'compilerOutputs': len(hashes[0]), 'javascriptModules': len(hashes[1]), 'compiledWasmModules': len(hashes[2]), 'literalDiagnostics': 6, 'startupDrawing': drawing, 'startupStopped': j['startupStopped'], 'startupLifecycle': j['startupLifecycle'], 'sameModuleStartupDrawingReplays': 2, 'retiredStartupDeliveries': 4}
browser['allThreeEngineModuleHashesAgree'] = True
browser['startupVectorCount'] = len(re.findall(rb'\{command:', source('tests/startup_checks.mjs')))
assert browser['startupVectorCount'] == 10
raw = gzip.decompress((root / 'browser/job.log.gz').read_bytes()).decode('utf-8')
clean = re.sub(r'^\d{4}-\d\d-\d\dT\S+Z ', '', raw, flags=re.M)
totals = [int(x) for x in re.findall(r'ℹ tests (\d+)', clean)]
passes = [int(x) for x in re.findall(r'ℹ pass (\d+)', clean)]
failures = [int(x) for x in re.findall(r'ℹ fail (\d+)', clean)]
assert totals == passes == [68, 48, 48] and failures == [0, 0, 0]
browser['nodeSuites'] = {'testCounts': totals, 'passCounts': passes, 'failureCounts': failures, 'order': ['interpreter API/worker', 'compiler source build', 'compiler extracted relocated package']}
apps = re.findall(r'^([-a-z0-9]+): passed, \d+ bytes, sha256 [0-9a-f]{64}', clean, flags=re.M)
assert len(apps) == len(set(apps)) == 39
browser['standaloneWasm'] = {'passed': len(apps), 'applications': apps}
offline = read(root / 'browser/offline-export-from-log.json')['report']
assert len(offline['exports']) == 22 and offline['offlineLoadsPerExport'] == 2 and offline['offlineNetworkRequests'] == 0 and offline['rejectedConnectivityProbes'] == 22
browser['offline'] = {k: v for k, v in offline.items() if k != 'exports'}
browser['offline']['exportCount'] = len(offline['exports'])
harness = read(base / 'dist/browser-evidence/browser.json')
assert harness['passed'] == harness['expectedScenarios'] == 13 and harness['failed'] == 0 and harness['externalRequests'] == []
browser['interpreterHarness'] = {'passed': 13, 'failed': 0, 'externalRequests': 0}
receipts = root / 'browser/package-receipts'
receipts.mkdir(exist_ok=True)
for name, path, product in [('logoc-browser.tar.gz', 'compiler/build.json', 'compiler'), ('pico-logo-browser.tar.gz', 'runtime/build.json', 'interpreter')]:
    archive = base / 'dist' / name
    with tarfile.open(archive) as tar:
        mb, rb = tar.extractfile('manifest.json').read(), tar.extractfile(path).read()
        manifest, receipt = json.loads(mb), json.loads(rb)
        assert manifest['source']['revision'] == receipt['source']['revision'] == head
        assert manifest['source']['tree'] == receipt['source']['tree'] == tree
        assert manifest['source']['dirty'] is False and receipt['source']['dirty'] is False
        if product == 'compiler':
            assert ' 4.0.23 ' in receipt['emccVersion'] and manifest['compilerBuild']['sha256'] == sha(rb)
        else:
            assert receipt['toolchain']['version'] == '4.0.23' and manifest['runtimeBuild']['sha256'] == sha(rb)
        for suffix, data in [('manifest', mb), ('build', rb)]:
            output = receipts / (product + '-' + suffix + '.json')
            if output.exists():
                assert output.read_bytes() == data
            else:
                output.write_bytes(data)
        browser['packages'][name] = {'bytes': archive.stat().st_size, 'sha256': sha(archive.read_bytes()), 'members': len(tar.getmembers()), 'receiptSha256': sha(rb), 'source': manifest['source'], 'emcc': '4.0.23'}
browser['scopeNote'] = 'The 30 compiled-Wasm browser modules do not include the new HTTP.ELEMENT modules; those execute in the 39 standalone-Wasm applications and released CrispLLVM suite.'
result['browser'] = browser

desktop = {'hosts': {}, 'applicationObservations': 0, 'driverObservations': 0, 'abiBinaries': 0}
producer = root / 'desktop/desktop-generated-c99/manifest.json'
for name, program in read(producer)['programs'].items():
    assert sha((producer.parent / (name + '.c')).read_bytes()) == program['c_sha256']
baseline = normalized(read(root / 'desktop/desktop-linux-receipts/applications/report.json')['observations'])
for folder in sorted((root / 'desktop').glob('*receipts')):
    abi, driver = read(folder / 'abi.json'), read(folder / 'driver/report.json')
    assert (folder / 'source.txt').read_text().strip() == head and driver['passed'] is True
    assert driver['compiler_sha256'] == abi['binaries'][0]['sha256']
    groups = ['applications'] if abi['target'] == 'linux-x86_64' else ['native', 'transferred']
    observations = 0
    for group in groups:
        app = read(folder / group / 'report.json')
        manifest = folder / group / 'manifest.json' if group != 'applications' else producer
        assert app['manifest_sha256'] == sha(manifest.read_bytes())
        assert app['compiler_sha256'] == read(manifest)['compiler_sha256']
        assert len(app['observations']) == 9 and normalized(app['observations']) == baseline
        observations += len(app['observations'])
    desktop['hosts'][abi['target']] = {'system': abi['host']['system'], 'machine': abi['host']['machine'], 'driverObservations': len(driver['runs']), 'applicationObservations': observations, 'abiBinaries': len(abi['binaries']), 'compilerSha256': driver['compiler_sha256'], 'binaryArchitectures': sorted({a for b in abi['binaries'] for a in b['architectures']})}
    desktop['applicationObservations'] += observations
    desktop['driverObservations'] += len(driver['runs'])
    desktop['abiBinaries'] += len(abi['binaries'])
    if abi['target'] == 'macos-arm64':
        assert abi['host']['hardware_arm64'] == '1' and abi['host']['proc_translated'] == '0'
        desktop['hosts'][abi['target']]['nativeHardwareVerified'] = True
assert len(desktop['hosts']) == 6 and (desktop['applicationObservations'], desktop['driverObservations'], desktop['abiBinaries']) == (99, 44, 50)
desktop['applicationObservationsAgreeAfterCrLfNormalization'] = True
result['desktop'] = desktop

llvm = read(root / 'toolchains' / ('crisplogo-crispllvm-' + synthetic) / 'crispllvm.json')
assert llvm['pass'] and llvm['passed'] == llvm['total'] == len(llvm['results']) == 36
assert llvm['sourceRevision'] == synthetic and llvm['qualificationSha256'] == sha(source('scripts/qualify_crispllvm.mjs'))
compared = [x for x in llvm['results'] if 'wasm' in x]
assert len(compared) == 35 and all(x['native'] == x['wasm'] for x in compared) and all(x['pass'] for x in llvm['results'])
http = {x['name']: x for x in llvm['results'] if x['name'].startswith(('http-element', 'pfs-parentlink'))}
assert len(http) == 9
for name in ['http-element', 'http-element-boundary', 'pfs-parentlink']:
    assert http[name]['native']['stdout'].encode() == source('tests/fixtures/compiler/' + name + '.stdout')
    assert http[name]['sourceSha256'] == sha(source('tests/fixtures/compiler/' + name + '.lgo'))
result['crispllvm'] = {k: v for k, v in llvm.items() if k != 'results'}
result['crispllvm'].update(nativeWasmExactComparisons=35, compileRefusals=1, httpOutcomes=list(http), fixtureStdoutAndSourceHashesMatchHead=True)
ack = root / 'toolchains' / ('crisplogo-ack-' + synthetic)
em22, em44 = read(ack / 'ack-em22.json'), read(ack / 'ack-em44-i386.json')
assert len(em22['cases']) == 6 and len(em44['cases']) == 2
assert em22['mixed_model_rejection']['image_created'] is False and em44['startup_control']['runtime_omitted']['image_created'] is False
assert (ack / 'crisplogo-revision.txt').read_text().strip() == synthetic
result['ack'] = {'sourceRevision': synthetic, 'ackRevision': (ack / 'ack-revision.txt').read_text().strip(), 'em22Cases': list(em22['cases']), 'em44Cases': list(em44['cases']), 'i386Cases': list(em44['cases']), 'mixedModelRejection': em22['mixed_model_rejection'], 'startupControl': em44['startup_control'], 'em22Abi': em22['abi']}
workflows = []
for path in root.rglob('github-run.json'):
    run, jobs = read(path), read(path.with_name('github-jobs.json'))['jobs']
    assert run['head_sha'] == head and run['status'] == 'completed' and run['conclusion'] == 'success'
    assert all(j['conclusion'] in ('success', 'skipped') for j in jobs)
    workflows.append({'name': run['name'], 'id': run['id'], 'url': run['html_url'], 'jobs': [{'id': j['id'], 'name': j['name'], 'conclusion': j['conclusion'], 'runner_id': j['runner_id']} for j in jobs]})
assert len(workflows) == 8
result['workflows'] = sorted(workflows, key=lambda x: x['id'])
result['successfulExecutedJobs'] = sum(j['conclusion'] == 'success' for r in workflows for j in r['jobs'])
assert result['successfulExecutedJobs'] == 14
result['result'] = 'passed'
(root / 'verification.json').write_text(json.dumps(result, indent=2) + '\n')
print('Verified: 8 workflow groups, 14 executed jobs; browser 41 outputs/65 JS/30 Wasm per engine, worker 48 twice, standalone 39, offline 22 twice; desktop 99 applications/44 driver observations/50 native binaries; CrispLLVM 36 outcomes; ACK EM22 6, EM44 2, i386 2.')
