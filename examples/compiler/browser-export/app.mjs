// Copyright 2026 CrispLogo contributors. MIT; see LICENSE.
const form = document.getElementById('editor');
const source = document.getElementById('source');
const compile = document.getElementById('compile');
const download = document.getElementById('download');
const diagnostic = document.getElementById('diagnostic');
let exportedSource = null;

function updateDownload() {
    if (exportedSource !== null) {
        download.hidden = false;
        download.textContent = source.value === exportedSource
            ? 'Download lesson.mjs' : 'Download last successful export';
    }
}

source.addEventListener('input', () => {
    updateDownload();
    if (!compile.disabled) {
        diagnostic.textContent = source.value === exportedSource
            ? 'Compiled lesson.lgo.' : 'Source edited. Compile to export these changes.';
    }
});

form.addEventListener('submit', async event => {
    event.preventDefault();
    if (compile.disabled) return;
    const submitted = source.value;
    compile.disabled = true;
    diagnostic.textContent = 'Compiling…';
    try {
        const {compileLogo} = await import('./runtime/compile-logo.mjs');
        const code = await compileLogo(submitted, {profile: 'js', filename: 'lesson.lgo'});
        const url = URL.createObjectURL(new Blob([code], {type: 'text/javascript;charset=utf-8'}));
        if (exportedSource !== null) URL.revokeObjectURL(download.href);
        download.href = url;
        exportedSource = submitted;
        updateDownload();
        diagnostic.textContent = source.value === submitted
            ? 'Compiled lesson.lgo.' : 'Compiled the earlier edit. Compile again to export the current source.';
    } catch (error) {
        const message = error instanceof Error ? error.message : String(error);
        diagnostic.textContent = source.value === submitted
            ? message : 'Earlier edit failed to compile.\n' + message;
    } finally {
        compile.disabled = false;
    }
});

compile.disabled = false;
