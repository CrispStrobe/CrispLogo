#!/usr/bin/env python3
"""Run relocated static Logo modules in real Chromium workers under a strict CSP."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from threading import Thread
import unittest

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / 'tests' / 'fixtures' / 'compiler'
CSP = "default-src 'none'; script-src 'self'; worker-src 'self'; connect-src 'none'; base-uri 'none'"

# Load this as an external module so the qualification itself obeys the page policy.
REPLAY = '''
import {LogoApplicationRunner} from './js-application.mjs';

async function replay() {
    const workers = [];
    const BrowserWorker = window.Worker;
    window.Worker = class extends BrowserWorker {
        terminations = 0;
        constructor(...args) { super(...args); workers.push(this); }
        terminate() { this.terminations++; super.terminate(); }
    };
    const runner = new LogoApplicationRunner();
    async function capture(name) {
        const events = [];
        const status = await runner.run(name + '.mjs', e => events.push(e));
        return {status, events};
    }
    try {
        const semantics = await capture('semantics');
        const squares = await capture('squares');
        const failure = await capture('failure');
        const stoppedEvents = [];
        let enteredLoop;
        const marker = new Promise(resolve => { enteredLoop = resolve; });
        const occupied = runner.run('loop.mjs', e => {
            stoppedEvents.push(e);
            if (e.type === 'write' && stoppedEvents.map(e => e.value).join('') === 'occupied\\n') enteredLoop();
        }).then(() => 'completed', e => e.name);
        await Promise.race([marker, occupied.then(result => { throw Error('Loop exited early: ' + result); })]);
        const retired = workers.at(-1);
        const retiredMessage = retired.onmessage, retiredError = retired.onerror;
        const busy = await capture('semantics').then(() => '', e => e.message);
        const didStop = runner.stop() && retired.terminations === 1;
        const restart = capture('semantics');
        const freshWorker = workers.at(-1) !== retired;
        // Deliver already-queued output, diagnostics and completion to the retired callbacks.
        for (const data of [{type:'write', value:'STALE'}, {type:'turtle', value:{}},
                            {type:'diagnostic', value:{}}, {type:'done', status:42}]) {
            retiredMessage(new MessageEvent('message', {data}));
        }
        retiredError(new ErrorEvent('error', {message:'retired worker failed'}));
        const stopped = await occupied, restarted = await restart;
        const badModule = await capture('missing').then(() => false, () => true);
        const afterFailure = await capture('semantics');
        return {semantics, squares, failure, stoppedEvents, busy, didStop, stopped, freshWorker,
                restarted, badModule, afterFailure, idleStop:runner.stop(),
                allTerminated:workers.every(worker => worker.terminations === 1)};
    } finally {
        runner.stop();
        window.Worker = BrowserWorker;
    }
}
function finish(record) {
    const output = document.createElement('pre');
    output.id = 'result';
    output.textContent = JSON.stringify(record);
    document.body.append(output);
}
replay().then(result => finish({result}), error => finish({error:String(error)}));
'''


class StaticModuleBrowserTest(unittest.TestCase):
    def test_relocated_modules_and_occupied_worker(self):
        with tempfile.TemporaryDirectory(prefix='Logo JS browser ') as temp:
            build = Path(temp)
            site = build / 'relocated exports'
            site.mkdir()
            sources = {
                'semantics': (FIXTURES / 'semantics.lgo').read_text(),
                'squares': (ROOT / 'examples/compiler/squares.lgo').read_text(),
                'failure': 'print "before\nprint 1 / 0\n',
                'loop': 'repeat 1000000 [if repcount = 1 [print "occupied] '
                        'repeat 1000000 [make "x repcount]]\n'
            }
            for name, source in sources.items():
                filename = name + '.lgo'
                (build / filename).write_text(source)
                output = build / (name + '.mjs')
                subprocess.run([COMPILER, '--target', 'js', filename, '-o', output], cwd=build,
                               check=True, timeout=15)
                output.replace(site / output.name)
            for name in ['js-application.mjs', 'js-application-worker.mjs']:
                shutil.copyfile(ROOT / 'compiler' / name, site / name)
            (site / 'index.html').write_text('<!doctype html><script type="module" src="replay.mjs"></script>')
            (site / 'replay.mjs').write_text(REPLAY)
            result = self.run_browser(site)

        console = '5\n90\n0\n-1\n120\n9\n3\ndone\n'
        for key in ['semantics', 'restarted', 'afterFailure']:
            self.assertEqual(result[key]['status'], 0)
            self.assertTrue(all(e['type'] == 'write' for e in result[key]['events']))
            self.assertEqual(''.join(e['value'] for e in result[key]['events']), console)
        self.assertEqual(result['failure']['status'], 1)
        failure = result['failure']['events']
        self.assertTrue(all(e['type'] == 'write' for e in failure[:-1]))
        self.assertEqual(''.join(e['value'] for e in failure[:-1]), 'before\n')
        self.assertEqual(failure[-1]['type'], 'diagnostic')
        diag = failure[-1]['value']
        self.assertEqual((diag['file'], diag['line'], diag['column']), ('failure.lgo', 2, 9))
        self.assertIn('divide by zero', diag['message'])

        trace = json.loads((FIXTURES / 'squares-trace.json').read_text())
        self.assertEqual(result['squares']['status'], 0)
        events = result['squares']['events']
        self.assertTrue(all(e['type'] == 'turtle' for e in events))
        edges = [e['value'] for e in events if e['value']['kind'] == 'line']
        self.assertEqual(len(edges), len(trace['segments']))
        for edge, segment in zip(edges, trace['segments']):
            for key, expected in zip(['x1', 'y1', 'x2', 'y2'], segment):
                self.assertAlmostEqual(edge[key], expected, delta=0.0001)
        last = events[-1]['value']
        self.assertEqual((last['kind'], last['pen_down'], last['visible']), ('pose', True, True))
        for key, expected in zip(['x2', 'y2', 'heading'], trace['pose']):
            self.assertAlmostEqual(last[key], expected, delta=0.0001)

        self.assertTrue(all(e['type'] == 'write' for e in result['stoppedEvents']))
        self.assertEqual(''.join(e['value'] for e in result['stoppedEvents']), 'occupied\n')
        self.assertIn('already running', result['busy'])
        self.assertEqual(result['stopped'], 'AbortError')
        self.assertTrue(result['didStop'] and result['freshWorker'] and result['badModule'])
        self.assertTrue(result['allTerminated'])
        self.assertFalse(result['idleStop'])

    def run_browser(self, site):
        class Handler(SimpleHTTPRequestHandler):
            def end_headers(self):
                self.send_header('Content-Security-Policy', CSP)
                super().end_headers()

            def log_message(self, *args):
                pass

        with ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=site)) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with sync_playwright() as playwright:
                    chromium = playwright.chromium.launch(executable_path=BROWSER or shutil.which('chromium'))
                    page = chromium.new_page()
                    response = page.goto(f'http://127.0.0.1:{server.server_port}/index.html')
                    self.assertEqual(response.headers['content-security-policy'], CSP)
                    observed = json.loads(page.locator('#result').text_content(timeout=20000))
                    self.assertNotIn('error', observed, observed)
                    print('Chromium', chromium.version)
                    return observed['result']
            finally:
                server.shutdown()
                thread.join()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--browser', help='Chromium executable; defaults to system or Playwright Chromium')
    args = parser.parse_args()
    COMPILER, BROWSER = args.compiler.resolve(), args.browser
    unittest.main(argv=[__file__])
