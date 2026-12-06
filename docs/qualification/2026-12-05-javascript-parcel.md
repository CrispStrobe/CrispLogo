# The archived Parcel game as a JavaScript module

The JavaScript compiler accepted Hello, Square and Parcel from the eleven reviewed sources on this branch. The [archive audit](../../scripts/audit_compiler_examples.py) verified the source hashes before compilation. The unchanged 873-byte Parcel source has SHA-256 `243910342533ee7cc2f1bddab50938f620d29e9d22e475fc7792a68630183c1f`.

## Execution

The Linux x86-64 interpreter, the relocated ES module under Node 24.22.3, and workers in Chromium 151.0.7922.34, Firefox 153.0 and WebKit 26.5 reproduced all four [reference transcripts](../../tests/fixtures/compiler/parcel-transcripts.json). Each run exited with status zero. The tests compare every prompt and line of output.

| Replies | Observed result |
| --- | --- |
| `bLuE`, `gold`, `gold`, `BLUE` | The fourth parcel brought both shelves to 7. The game printed `Balanced delivery!`. |
| Four replies of `blue` | The blue shelf reached 14 and the gold shelf stayed at 0. The game printed `Uneven delivery.`. |
| `red` | The first prompt was followed by `Delivery ended. Enter parcel to start again.`. |
| EOF at the first prompt | The game printed `Delivery ended.`. |

Each browser stopped an occupied worker and started a new Parcel game. The worker copied the supplied input view. Mutating the caller's bytes after launch did not affect the game. A subsequent run with no input saw EOF. The [worker replay](../../tests/test_javascript_browser.mjs) also checks that delayed events from a stopped worker cannot change the new run.

## Compiler and download

The 496,984-byte WebAssembly compiler built with Emscripten 4.0.23 had SHA-256 `4841678f53c708f06880c50639be88e536111dc946458de5b3d99c294bd51430`. With the authored filename `parcel.lgo`, native `logoc` and this compiler in Node and all three browsers emitted the same module, SHA-256 `e8e0079dd65f79c5a243fa10bb27d581135e99e5f7e012471a38251e562f6a8e`. The editor uses `lesson.lgo` as its diagnostic filename. Its Parcel download matched the native export under that name, SHA-256 `d98dfce8deffd0f5e3b32a50842a02db28b66505ccb061dadea0da8d10d98af4`. Chromium played that download twice after going offline and reproduced the balanced transcript. A failed edit preserved the preceding successful download. [Browser compiler comparison](../../tests/test_browser_compiler.mjs) · [Offline editor replay](../../tests/test_browser_js_export.py)

## Replay

Build the host and tests presets, then run these commands from the repository root.

```sh
node --test tests/test_js_export.mjs
python3 scripts/audit_compiler_examples.py --target js
```

The [browser workflow](../../.github/workflows/browser.yml) contains the pinned compiler build, engine setup and replay commands. The [host contract](../LOGO-COMPILER.md#run-parcel-with-byte-input) shows how to supply the game with replies.
