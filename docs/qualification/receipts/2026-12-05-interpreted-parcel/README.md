# Interpreted Parcel for Linux x86-64

[Download Parcel for Linux x86-64](parcel-linux-x86_64.zip). Extract it with a utility that preserves Unix executable permissions and start the game.

```sh
unzip parcel-linux-x86_64.zip -d parcel
./parcel/play
```

Type `blue` or `gold` and press Enter for each of the four parcels. Run the launcher again to restart. Editing the extracted `parcel.lgo` changes the program on the next run. The package needs a Linux x86-64 host with `/bin/sh`, `readlink -f`, the ELF loader, glibc and libm. The executable imports `fmodf@GLIBC_2.38` from libm. The replay ran on Debian 13 with glibc 2.41.

## Package identity

| Item | Bytes | SHA-256 |
| --- | ---: | --- |
| Parcel ZIP (12 files) | 590,829 | `2ff065a17187b5de80d56e05f59660ecddeda15ea49e11de9442292b4093851b` |
| Qualified Linux host archive | 240,486 | `5c9e8030276be783adf9debb512b26677cd85e52698b3a69da59013c4e57b501` |
| Interpreter in the archive | 576,528 | `9d35ed1329c60fe3f902d9ac333e21f4da0effb9618472ca6113ae0752371347` |
| Reviewed example-source ZIP | 44,009 | `00b2899c94de48cd295b294b287e5a8d55510a7fe7ba0bbd2d1608a5011fe130` |
| Parcel source | 873 | `243910342533ee7cc2f1bddab50938f620d29e9d22e475fc7792a68630183c1f` |

The eight files under `runtime/` preserve the bytes and modes of the [qualified Linux package](https://github.com/CrispStrobe/CrispLogo/blob/f5fa0f97c2a985d1ff8194f12e88bf17c5a650b4/docs/qualification/receipts/2026-12-04-distribution/README.md), including the Pico Logo, littlefs, PCG and Tailwind notices. Its manifest identifies interpreter source revision `b0ebf8a`. The game comes from `games/parcel` in the [reviewed source ZIP](../2026-12-04-mit-source/pico-logo-example-sources.zip). The application manifest records both archive digests and the mode, size and SHA-256 of every payload file.

## Replay

| Input | Last output line | Stdout bytes |
| --- | --- | ---: |
| `bLuE`, `gold`, `gold`, `BLUE` | `Balanced delivery!` | 276 |
| Four `blue` replies | `Uneven delivery.` | 275 |
| `red` | `Delivery ended. Enter parcel to start again.` | 135 |
| EOF at the first prompt | `Delivery ended.` | 106 |

All four full transcripts matched the [golden output](../../../../tests/fixtures/compiler/parcel-transcripts.json), with empty stderr and exit status zero. The comparison ran against the packaged launcher after relocation and independently against a native build of [main at c9e996c](https://github.com/CrispStrobe/CrispLogo/commit/c9e996c8bcead7f13db3012e3ccb35320c9dcf24). The [recorded replay](replay.json) includes both sets of transcript hashes and the live exchange. The launcher displayed each weight before it received its CRLF-terminated reply. Replacing the extracted program with `print 6 * 7` and restarting printed `42`.

The [package tests](../../../../tests/test_package_parcel.py) rebuild into separate locations, compare the two ZIPs byte for byte, unzip and move the application, then invoke it from an unrelated working directory. They check that changes to the source, ELF, launcher mode or member list invalidate the ZIP, and that a failed or repeated build preserves an existing output.

To reproduce from the repository root with Python 3 and a full Git checkout, use new output paths for the two ZIPs.

```sh
work=$(mktemp -d)
git show f5fa0f97c2a985d1ff8194f12e88bf17c5a650b4:docs/qualification/receipts/2026-12-04-distribution/pico-logo-linux-x86_64.tar.gz > "$work/host.tar.gz"
python3 scripts/package_parcel.py build --runtime "$work/host.tar.gz" --output "$work/first.zip"
python3 scripts/package_parcel.py build --runtime "$work/host.tar.gz" --output "$work/second.zip"
cmp "$work/first.zip" "$work/second.zip"
python3 scripts/package_parcel.py verify "$work/first.zip"
python3 tests/test_package_parcel.py --runtime "$work/host.tar.gz" -v
```
