#!/usr/bin/env python3
"""Exercise Logo source, keyboard events and the SDL window on the dummy driver."""

import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import time
import unittest


DRIVER = Path(sys.argv.pop(1)).resolve()


class SdlHostTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="crisplogo-sdl-")
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.source = self.directory / "edited project.lgo"
        self.out = self.directory / "stdout"
        self.err = self.directory / "stderr"
        self.frame = self.directory / "window.bmp"

    def edit(self, source):
        replacement = self.source.with_suffix(".new")
        replacement.write_text(source, encoding="ascii")
        replacement.replace(self.source)

    def start(self, source, capture_frame=False):
        self.edit(source)
        args = [DRIVER, self.source]
        if capture_frame:
            args.append(self.frame)
        with self.out.open("wb") as out, self.err.open("wb") as err:
            self.app = subprocess.Popen(
                args, cwd=self.directory, stdin=subprocess.PIPE, stdout=out, stderr=err,
                env={**os.environ, "SDL_VIDEODRIVER": "dummy"},
            )
        self.addCleanup(self.stop_child, self.app)

    @staticmethod
    def stop_child(app):
        if app.poll() is None:
            app.kill()
        app.stdin.close()
        app.wait(timeout=5)

    def send(self, *events):
        self.app.stdin.write(("\n".join(events) + "\n").encode("utf-8"))
        self.app.stdin.flush()

    def wait_for(self, expected, *, error=False):
        path = self.err if error else self.out
        deadline = time.monotonic() + 5
        while expected not in path.read_bytes():
            if self.app.poll() is not None or time.monotonic() >= deadline:
                self.fail(f"Waiting for {expected!r}, stdout={self.out.read_bytes()!r}, "
                          f"stderr={self.err.read_bytes()!r}")
            time.sleep(0.01)

    def finish(self, event="quit", status=0):
        self.send(event)
        self.app.stdin.close()
        self.assertEqual(self.app.wait(timeout=5), status, self.err.read_bytes())
        if status == 0:
            self.assertEqual(self.err.read_bytes(), b"")

    def test_restart_discards_workspace_partial_input_and_old_drawing(self):
        self.start('ht\nlt 90\nfd 35\nmake "old 17\nprint "first\nprint rw\n'
                   'print "stale\n', capture_frame=True)
        self.wait_for(b"first\n")
        self.send("text abandoned")
        self.edit('ht\nprint name? "old\nrepeat 4 [fd 20 rt 90]\n'
                  'rt 90 pu fd 30 pd fd 10\nprint "reply\nprint rw\nprint "drawn\n')
        self.send("F5")
        self.wait_for(b"reply\n")
        self.send("text Goldé", "Backspace", "Return")
        self.wait_for(b"drawn\n")
        self.finish()
        self.assertEqual(self.out.read_bytes(), b"first\nfalse\nreply\nGold\ndrawn\n")

        self.assert_pixels({
            (255, 255, 255): [(0, 10), (10, 20), (20, 10), (10, 0), (35, 0)],
            (0, 0, 0): [(10, 10), (25, 0), (-10, 0)],
        })

    def assert_pixels(self, samples):
        # The driver saves the actual window as a bottom-up, 24-bit BGR BMP.
        bmp = self.frame.read_bytes()
        self.assertEqual(bmp[:2], b"BM")
        offset, = struct.unpack_from("<I", bmp, 10)
        width, height = struct.unpack_from("<ii", bmp, 18)
        bits, = struct.unpack_from("<H", bmp, 28)
        self.assertEqual((width, height, bits), (320, 240, 24))
        stride = (width * 3 + 3) & ~3
        for rgb, points in samples.items():
            for x, y in points:
                row = height - 1 - (height // 2 - y)
                i = offset + row * stride + (width // 2 + x) * 3
                self.assertEqual(tuple(reversed(bmp[i:i + 3])), rgb, (x, y))

    def test_window_clips_diagonal_from_beyond_both_edges(self):
        self.start('ht window pu setpos [-100000 -100000]\n'
                   'pd setpos [100000 100000]\nprint "drawn\n', capture_frame=True)
        self.wait_for(b"drawn\n")
        self.finish()
        self.assert_pixels({
            (255, 255, 255): [(-119, -119), (0, 0), (120, 120)],
            (0, 0, 0): [(-119, -118), (0, 1), (119, 120)],
        })

    def test_palette_edits_recolour_ink_and_restore_the_selected_background(self):
        drawing = 'ht setpalette 248 [1 2 3] setbg 248\nsetpc 248 fd 30\nsetpalette 248 [4 5 6]\n'
        for command, samples in [
            ("", {(4, 5, 6): [(0, 15)], (1, 2, 3): [(10, 15)]}),
            ("restorepalette", {(255, 0, 0): [(0, 15), (10, 15)]}),
        ]:
            with self.subTest(command=command):
                self.start(drawing + command + '\nprint "drawn\n', capture_frame=True)
                self.wait_for(b"drawn\n")
                self.finish()
                self.assert_pixels(samples)

    def test_eof_applies_to_one_run(self):
        self.start('print "eof\nprint list? rw\nprint list? rw\nprint "done\n')
        self.wait_for(b"eof\n")
        self.send("eof")
        self.wait_for(b"done\n")
        self.edit('print "fresh\nprint rw\n')
        self.send("F5")
        self.wait_for(b"fresh\n")
        self.send("text Blue", "Return")
        self.wait_for(b"Blue\n")
        self.finish("Escape")
        self.assertEqual(self.out.read_bytes(), b"eof\ntrue\ntrue\ndone\nfresh\nBlue\n")

    def test_character_and_line_readers_share_queued_input(self):
        self.start('print "ready\nprint readchar\nprint readchars 2\n'
                   'catch "error [print rw]\nprint first error\nprint rw\n')
        self.wait_for(b"ready\n")
        # The character reads consume abc. The long line crosses the stream
        # buffer boundary. Its caught error must leave the next reply intact.
        self.send("text abc", *(["text " + "x" * 30] * 36), "Return",
                  "text recovered", "Return")
        self.wait_for(b"recovered\n")
        self.finish()
        self.assertEqual(self.out.read_bytes(), b"ready\na\nbc\n74\nrecovered\n")

    def test_quit_interrupts_read_loop_and_wait(self):
        for operation in ["print rw", "forever []", "wait 60000"]:
            with self.subTest(operation=operation):
                self.start(f'print "waiting\n{operation}\nprint "stale\n')
                self.wait_for(b"waiting\n")
                self.finish()
                self.assertEqual(self.out.read_bytes(), b"waiting\n")

    def test_unsupported_turtle_command_reports_its_name_and_line(self):
        for command in ["wrap", "stamp"]:
            with self.subTest(command=command):
                self.start(f'print "start\n{command}\nprint "stale\n')
                self.wait_for(b"edited project.lgo:2:", error=True)
                self.finish(status=1)
                self.assertIn(f"i can't run {command} on this device".encode(),
                              self.err.read_bytes().lower())
                self.assertEqual(self.out.read_bytes(), b"start\n")

    def test_logo_error_keeps_authored_line_and_failure_status(self):
        self.start('print "start\nunknown.sdl.command\nprint "stale\n')
        self.wait_for(b"edited project.lgo:2:", error=True)
        self.finish(status=1)
        self.assertIn(b"unknown.sdl.command", self.err.read_bytes().lower())
        self.assertEqual(self.out.read_bytes(), b"start\n")


if __name__ == "__main__":
    unittest.main()
