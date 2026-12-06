# Linux desktop interpreter

`logo-sdl FILE` runs a Logo source file in a 640 × 480 turtle window. Start it from a terminal to see printed output and diagnostics. Edit the source with your usual editor and press **F5** in the graphics window to run the saved file again.

## Build and run

On Debian or Ubuntu, install a C compiler, CMake, Ninja, pkg-config and `libsdl2-dev`. From the repository root, run:

```sh
cmake --preset=host -DLOGO_BUILD_SDL_HOST=ON
cmake --build --preset=host --target logo-sdl
cmake --install build-host --prefix "$PWD/build-host/desktop"
cd build-host/desktop
bin/logo-sdl share/crisplogo-sdl/examples/square.lgo
```

The installed example draws a square with four 80-unit sides and prints `Square complete`. The window stays open so you can inspect the drawing. Change `forward 80` to `forward 40`, save, and press **F5** to see the smaller square. You can move the install directory and launch the executable from a different working directory. Relative Logo file operations use the process working directory.

| In the graphics window | What happens |
| --- | --- |
| Type a reply, then press Enter | `READWORD` or `READLIST` consumes the line. The title shows the pending reply. Backspace edits it. |
| Type a character | `READCHAR` can consume it immediately. Character reads use UTF-8 bytes. |
| Ctrl+D | Finishes buffered input and supplies EOF to later reads in this run. |
| F5 | Interrupts the run, reopens the source file and starts with new variables, keyboard input and drawing state. |
| Escape or close the window | Exits, including during an input prompt, a Logo wait or an empty `FOREVER` loop. |

An uncaught Logo error goes to the terminal with the source filename and line. You can correct the file and press F5 in the same window. Closing the window after an execution error returns exit status 1.

## Drawing profile

The Linux adapter draws a single turtle. Coordinates are centered, positive Y points up, and heading zero points north. The default pen is white on black. `WINDOW` clips the visible stroke while keeping the off-screen position. Resizing scales the drawing equally along both axes and centers it. The margins take the current background colour. Movement, turns, arcs, pen modes and width, indexed colours, mutable palette entries, clear, and turtle visibility use interpreter commands. Turtle operations outside this profile, including `WRAP`, `FENCE` and `STAMP`, give a source-positioned device diagnostic. Mouse interaction and audio are future desktop work.

The Linux host CI job publishes the tested installation as `crisplogo-sdl-linux-x86_64.tar.gz`. Extract it and run `bin/logo-sdl share/crisplogo-sdl/examples/square.lgo` from the extracted directory. The installation contains the executable, the editable square and five notices. They cover Pico Logo, the Tailwind palette, PCG, littlefs and SDL2. The system supplies the SDL2 shared library (2.0.5 or later) and its display backend. The SDL notice is from the [SDL 2.32.4 source release](https://github.com/libsdl-org/SDL/blob/release-2.32.4/LICENSE.txt).

## Reproduce the Linux checks

The SDL regression uses the same interpreter and event loop as the executable. It drives SDL keyboard events, checks output and source errors, and reads back the window surface.

```sh
cmake --preset=tests -DLOGO_BUILD_SDL_HOST=ON
cmake --build --preset=tests
ctest --preset=tests --output-on-failure
```

The separate X11 replay launches the installed executable by path, inspects its X11 pixels and sends keys through XTEST. It checks each edge of the installed square, a separate stroke and the blank pen-up gap. It types a reply, widens the window to 800 × 480 and checks the square and background margins. It reloads during the second pending read, verifies the old drawing and variables were cleared, and quits the edited program inside `FOREVER []`.

On Debian or Ubuntu with `xvfb`, `xauth` and `python3-xlib` installed, run from the repository root:

```sh
stage=$(mktemp -d)
cmake --install build-host --prefix "$stage/original"
mv "$stage/original" "$stage/moved desktop"
xvfb-run -a /usr/bin/python3 tests/test_sdl_x11.py "$stage/moved desktop"
```

On Linux x86-64, all 86 CTest targets, 61 text-host CLI tests and four REPL golden fixtures passed. The eight SDL regression cases passed on 20 consecutive runs. The freshly extracted executable passed the X11 replay, including the 800 × 480 resize, three times with GCC 14.2.0, SDL 2.32.4 and a 24-bit Xorg 1.21.1.16 virtual display. [SDL regressions](../tests/test_sdl_host.py) · [Installed executable replay](../tests/test_sdl_x11.py)
