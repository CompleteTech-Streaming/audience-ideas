import io
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import main

SCRIPT = str(Path(__file__).with_name("main.py"))
ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def assert_fits(lines):
    assert len(lines) == 18
    for line in lines:
        assert len(ANSI.sub("", line)) == 60
        assert line.endswith("\x1b[0m")


def test_once_prints_one_colour_picture_quickly():
    done = subprocess.run([sys.executable, SCRIPT, "--once"], timeout=2,
                          capture_output=True, encoding="utf-8")
    assert done.returncode == 0 and done.stderr == ""
    assert "\x1b[38;2;" in done.stdout
    assert_fits(done.stdout.splitlines())


def test_every_frame_fits_the_terminal():
    for frame in range(0, main.LOOP * 2):
        assert_fits(main.render(frame))


def test_the_picture_moves_and_the_page_turns():
    assert main.scene(0) != main.scene(1)


    def fox_only(frame):
        px = [[(0, 0, 0)] * main.W for _ in range(main.H)]
        main.fox(px, frame)
        return px

    assert fox_only(0) != fox_only(62)


def test_colours_stay_in_range():
    for frame in (0, 21, 62, 119):
        for row in main.scene(frame):
            assert all(0 <= v <= 255 for colour in row for v in colour)


def test_animate_restores_the_terminal_on_ctrl_c():
    def interrupt(_):
        raise KeyboardInterrupt

    out = io.StringIO()
    main.animate(out, sleep=interrupt)
    assert out.getvalue().endswith("\x1b[0m\x1b[?25h\x1b[?1049l")


def test_real_ctrl_c_ends_cleanly():
    proc = subprocess.Popen([sys.executable, SCRIPT], stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    try:
        proc.stdout.read(100)  # it is drawing now
        time.sleep(0.2)
        proc.send_signal(signal.SIGINT)
        out, err = proc.communicate(timeout=5)
    finally:
        proc.kill()
    assert proc.returncode == 0 and err == b""
    assert out.endswith(b"\x1b[?25h\x1b[?1049l")
