#!/usr/bin/env python3
"""Run the installed executable outside the checkout on a private X11 display."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from Xlib import X, XK, display


def check_install(prefix):
    binary = prefix / "bin/logo-sdl"
    data = prefix / "share/crisplogo-sdl"
    root = Path(__file__).resolve().parents[1]
    expected = {
        "pico-logo-MIT.txt": "LICENSE",
        "tailwindcss-MIT.txt": "third_party/tailwindcss/LICENSE",
        "pcg-MIT.txt": "third_party/pcg/LICENSE-MIT.txt",
        "littlefs-BSD-3-Clause.txt": "third_party/littlefs/LICENSE.md",
        "SDL2-zlib.txt": "third_party/sdl2/LICENSE.txt",
    }
    members = {p.relative_to(prefix).as_posix() for p in prefix.rglob("*") if p.is_file()}
    allowed = {"bin/logo-sdl", "share/crisplogo-sdl/examples/square.lgo"}
    allowed.update(f"share/crisplogo-sdl/licenses/{name}" for name in expected)
    assert members == allowed, f"unexpected or missing install members: {members ^ allowed}"
    for name, original in expected.items():
        assert (data / "licenses" / name).read_bytes() == (root / original).read_bytes(), name
    assert (data / "examples/square.lgo").read_bytes() == (root / "web/examples/square.lgo").read_bytes()
    return binary, (data / "examples/square.lgo").read_text()


def verify(prefix):
    binary, square = check_install(prefix)
    server = display.Display()
    try:
        with tempfile.TemporaryDirectory(prefix="logo desktop ") as work:
            directory = Path(work)
            source = directory / "drawing.lgo"
            source.write_text(square + 'rt 90 pu fd 100 pd fd 10\nmake "remember 17\n'
                              'print "reply\nprint rw\nsetpalette 1 [0 0 255]\nsetbg 1\n'
                              'print "again\nprint rw\nprint "stale\n')
            out, err = directory / "output", directory / "errors"
            with out.open("wb") as stdout, err.open("wb") as stderr:
                app = subprocess.Popen([binary, source.name], cwd=directory, stdin=subprocess.DEVNULL,
                                       env={**os.environ, "SDL_VIDEODRIVER": "x11"},
                                       stdout=stdout, stderr=stderr)
            try:
                def wait_for(read, label):
                    deadline = time.monotonic() + 8
                    while time.monotonic() < deadline and app.poll() is None:
                        value = read()
                        if value:
                            return value
                        time.sleep(0.02)
                    raise RuntimeError(f"{label}: exit={app.poll()} stdout={out.read_bytes()!r} "
                                       f"stderr={err.read_bytes()!r}")

                wait_for(lambda: b"reply\n" in out.read_bytes(), "initial drawing")
                # The replay owns its virtual display (Xvfb or Xorg dummy) and has no window manager.
                window = wait_for(lambda: next((w for w in server.screen().root.query_tree().children
                                                if (w.get_wm_name() or "").startswith("CrispLogo")), None),
                                  "SDL window")
                window.set_input_focus(X.RevertToParent, X.CurrentTime)
                server.sync()

                def key(name):
                    code = server.keysym_to_keycode(XK.string_to_keysym(name))
                    assert code, name
                    server.xtest_fake_input(X.KeyPress, code)
                    server.xtest_fake_input(X.KeyRelease, code)
                    server.sync()

                geometry = window.get_geometry()
                white, black = server.screen().white_pixel, server.screen().black_pixel
                byteorder = "little" if server.display.info.image_byte_order == X.LSBFirst else "big"

                def pixel(x, y):
                    result = window.get_image(geometry.width // 2 + x, geometry.height // 2 - y,
                                              1, 1, X.ZPixmap, 0xffffffff)
                    return int.from_bytes(result.data, byteorder) & ((1 << result.depth) - 1)

                ink = [(0, 40), (40, 80), (80, 40), (40, 0), (105, 0)]
                blank = [(40, 40), (90, 0)]
                wait_for(lambda: all(pixel(*p) == white for p in ink), "four edges and detached stroke")
                assert all(pixel(*p) == black for p in blank), "interior or pen-up gap painted"
                for name in ("b", "l", "u", "e", "Return"):
                    key(name)
                wait_for(lambda: b"blue\nagain\n" in out.read_bytes(), "typed reply")

                # Widen the window without changing its height. The square must keep
                # 80-pixel sides and both margins must follow the selected background.
                window.configure(width=800, height=480)
                server.sync()
                geometry = window.get_geometry()
                assert (geometry.width, geometry.height) == (800, 480)
                blue = server.screen().default_colormap.alloc_named_color("blue").pixel
                wait_for(lambda: all(pixel(*p) == white for p in ink)
                         and all(pixel(*p) == blue for p in [(-365, 0), (365, 0), (40, 40)]),
                         "undistorted square and background after resize")

                # Reload while the first program is waiting for another answer.
                source.write_text('ht\nprint name? "remember\nprint "running\nforever []\nprint "stale\n')
                key("F5")
                wait_for(lambda: b"false\nrunning\n" in out.read_bytes(), "edited source and fresh workspace")
                wait_for(lambda: all(pixel(*p) == black for p in ink), "fresh canvas")
                key("Escape")
                assert app.wait(timeout=5) == 0, err.read_bytes()
                assert out.read_bytes() == b"Square complete\nreply\nblue\nagain\nfalse\nrunning\n"
                assert err.read_bytes() == b"", err.read_bytes()
            finally:
                if app.poll() is None:
                    app.kill()
                app.wait()
    finally:
        server.close()
    print("Relocated logo-sdl passed X11 drawing and resize, XTEST keyboard input, F5 and busy quit.")


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve())
