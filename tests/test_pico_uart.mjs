// Copyright 2026 CrispStrobe contributors. MIT; see LICENSE.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {join, resolve} from 'node:path';
import {test} from 'node:test';
import {pathToFileURL} from 'node:url';

assert.ok(process.env.BRICKWRIGHT_TREE, 'Set BRICKWRIGHT_TREE to a checkout with its locked dependencies installed');
const brickwright = resolve(process.env.BRICKWRIGHT_TREE);
const requireFromBrickwright = createRequire(join(brickwright, 'package.json'));
const {createRp2040jsAdapter} = await import(pathToFileURL(requireFromBrickwright.resolve('bw-board/rp2040js-adapter.js')));
const {parseUF2, FLASH_BASE} = await import(pathToFileURL(requireFromBrickwright.resolve('bw-board/uf2.js')));
const {activateConfig, sha256Hex} = await import(pathToFileURL(
    join(brickwright, 'overlay/scratch-gui/src/lib/bw-machines/activate.js')));
const artifacts = resolve(process.env.LOGO_PICO_ARTIFACTS ?? 'build-pico-uart');
const fixtures = new URL('./fixtures/compiler/', import.meta.url);
const exitPrefix = '\x1elogo-exit ';
const errorPrefix = '\x1elogo-error ';

const inlineFile = bytes => `data:application/octet-stream;base64,${bytes.toString('base64')}`;

function manifest(uf2, sha256) {
    return {
        title: 'Compiled Logo for Pico', machine: 'rp2040js', executionMode: 'functional', boot: true,
        slots: {flash: {url: inlineFile(uf2), sha256}}
    };
}

async function imageFor(name) {
    const root = join(artifacts, name, 'logo_pico');
    const [uf2, binary] = await Promise.all([readFile(`${root}.uf2`), readFile(`${root}.bin`)]);
    assert.ok(uf2.length > 0 && uf2.length % 512 === 0);
    const blocks = uf2.length / 512;
    assert.equal(blocks, Math.ceil(binary.length / 256));
    for (let i = 0; i < blocks; i++) {
        const offset = i * 512;
        assert.equal(uf2.readUInt32LE(offset + 8), 0x2000, 'UF2 flash family flag');
        assert.equal(uf2.readUInt32LE(offset + 12), FLASH_BASE + i * 256, 'contiguous flash address');
        assert.equal(uf2.readUInt32LE(offset + 16), 256, 'UF2 payload length');
        assert.equal(uf2.readUInt32LE(offset + 20), i, 'UF2 block index');
        assert.equal(uf2.readUInt32LE(offset + 24), blocks, 'UF2 block count');
        assert.equal(uf2.readUInt32LE(offset + 28), 0xe48bff56, 'RP2040 family');
        assert.equal(uf2.readUInt32LE(offset + 508), 0x0ab16f30, 'UF2 footer');
    }
    const active = await activateConfig(manifest(uf2, await sha256Hex(uf2)));
    assert.equal(active.debugRunnerOptions.targetKind, 'rp2040js');
    assert.equal(active.debugRunnerOptions.bootMedia.profile, 'uf2');
    const {base, image} = parseUF2(active.debugRunnerOptions.bootMedia.bytes);
    assert.equal(base, FLASH_BASE);
    assert.deepEqual(Buffer.from(image.subarray(0, binary.length)), binary);
    return image;
}

async function boot(name) {
    const image = await imageFor(name);
    const adapter = createRp2040jsAdapter();
    const {core} = adapter;
    let output = '';
    adapter.onSerial(byte => { output += String.fromCharCode(byte); });
    adapter.bootFromFlash(image);
    const stackTop = core.SP;
    let stackFloor = stackTop;
    const step = core.executeInstruction.bind(core);
    core.executeInstruction = () => {
        stackFloor = Math.min(stackFloor, core.SP);
        return step();
    };
    function advanceUntil(match) {
        for (let n = 0; n < 1000 && !match.test(output); n++) adapter.advanceNs(100_000);
        assert.match(output, match, 'UART progress within 100 ms of simulated time');
        assert.equal(adapter.takeResetRequest(), null);
        assert.ok(stackFloor > stackTop - 4096, 'Pico core 0 stays within its reserved stack');
    }
    return {
        advanceUntil,
        send: text => adapter.sendSerial(Buffer.from(text)),
        get output() { return output; },
        get stackBytes() { return stackTop - stackFloor; }
    };
}

test('generated Pico hello boots from UF2 and reports a successful exit', async t => {
    const pico = await boot('hello');
    pico.advanceUntil(/\x1elogo-exit 0\n/);
    assert.equal(pico.output, `Hello from Pico Logo\n${exitPrefix}0\n`);
    t.diagnostic(`Hello peak stack use ${pico.stackBytes} bytes`);
});

test('Machines rejects a modified Pico application with the original checksum', async () => {
    const uf2 = await readFile(join(artifacts, 'hello/logo_pico.uf2'));
    const sha256 = await sha256Hex(uf2);
    uf2[288] ^= 1;
    await assert.rejects(activateConfig(manifest(uf2, sha256)), /^Error: flash: sha256 mismatch/);
});

const transcripts = JSON.parse(await readFile(new URL('parcel-transcripts.json', fixtures), 'utf8'));
for (const {name, stdin, stdout} of transcripts) {
    test(`generated Pico Parcel responds to UART input after each prompt (${name})`, async t => {
        const pico = await boot('parcel');
        const endings = ['\r', '\r\n', '\n'];
        const inputs = stdin ? stdin.trimEnd().split('\n').map((line, i) => line + endings[i % endings.length]) : ['\x04'];
        for (const [index, input] of inputs.entries()) {
            const weight = index + 2;
            pico.advanceUntil(new RegExp(`Parcel weight ${weight} Choose blue or gold\\.\\n$`));
            pico.send(input);
        }
        pico.advanceUntil(/\x1elogo-exit 0\n/);
        assert.equal(pico.output, stdout + exitPrefix + '0\n');
        t.diagnostic(`Parcel ${name} peak stack use ${pico.stackBytes} bytes`);
    });
}

test('generated Pico program reports a positioned failure and stops before the next PRINT', async t => {
    const pico = await boot('error');
    pico.advanceUntil(/\x1elogo-exit 1\n/);
    assert.equal(pico.output, `before\n${errorPrefix}pico-uart-error.lgo:3:7: Can't divide by zero\n${exitPrefix}1\n`);
    t.diagnostic(`Runtime failure peak stack use ${pico.stackBytes} bytes`);
});
