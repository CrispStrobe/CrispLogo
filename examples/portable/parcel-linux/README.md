# Parcel for Linux x86-64

Balance four parcels between the blue and gold shelves. In a terminal,
extract the ZIP with `unzip` and run `./play` from the extracted directory.
Type `blue` or `gold` and press Enter after each prompt. Run `./play` again
for a new game. You can also supply the four choices on standard input.

```sh
printf 'blue\ngold\ngold\nblue\n' | ./play
```

The shelves each finish at 7 and the game prints `Balanced delivery!`.
An empty input stream ends the game at the first prompt.

The launcher runs the included `parcel.lgo` with the Pico Logo text
interpreter. The game uses no external assets or network services. You can
edit the extracted source and run it again. The packaged launcher needs
`/bin/sh`, `readlink -f`, and a Linux x86-64 system with the ELF loader,
glibc and libm listed in `runtime/manifest.json`. The executable uses
versioned symbols through `GLIBC_2.38`.

Parcel is an original MIT-licensed example from the CrispLogo fork. The
interpreter's notices and credits are in `runtime/licenses/` and
`runtime/README.md`. The application manifest records the two supplier
archives and the hashes and permissions of the distributed files.
