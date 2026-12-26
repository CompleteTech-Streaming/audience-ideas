import io
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import main

HERE = Path(__file__).resolve().parent
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_sprites_are_rectangular_and_use_known_colours():
    for sprite in (main.FOX, main.TAIL):
        assert len({len(line) for line in sprite}) == 1
        assert set("".join(sprite)) <= set(main.PALETTE) | {"."}


def test_every_frame_fits_the_terminal():
    for frame in range(0, 600, 7):
        lines = main.render(frame)
        assert len(lines) == main.ROWS
        assert all(len(ANSI.sub("", line)) == main.WIDTH for line in lines)


def test_eyes_blink_and_open_again():
    x, y = main.FOX_X + main.EYE_COLS[0], main.FOX_Y + main.EYE_ROW

    def eye(frame):
        pixels = [row[:] for row in main.BACKGROUND]
        main.draw_fox(pixels, frame)
        return pixels[y][x]

    assert eye(0) == main.PALETTE["K"]
    assert eye(30) == main.PALETTE["O"]
    assert eye(32) == main.PALETTE["K"]


def test_page_turns_in_order_then_reading_resumes():
    phases = [main.page_phase(f) for f in range(49, 57)]
    assert phases == [0, 1, 1, 2, 2, 3, 3, 0]


def test_snow_stays_on_screen_and_off_the_fox():
    for frame in range(0, 400, 5):
        assert all(0 <= c < main.WIDTH and 0 <= r < main.ROWS
                   for c, r, _ in main.snowflakes(frame))
        for r, row in enumerate(main.scene(frame)):
            for c, (char, _, _) in enumerate(row):
                if char != "▀":
                    assert not main.on_fox(c, r)


def test_picture_moves():
    assert main.render(0) != main.render(8)


def test_ctrl_c_restores_the_terminal(monkeypatch):
    def interrupt(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", interrupt)
    out = io.StringIO()
    main.animate(out)
    assert out.getvalue().endswith("\x1b[0m\x1b[?25h\x1b[?1049l")


def test_real_interrupt_ends_cleanly():
    child = subprocess.Popen([sys.executable, str(HERE / "main.py")],
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        child.stdout.read(100)          # the animation has started
        time.sleep(0.2)
        child.send_signal(signal.SIGINT)
        out, err = child.communicate(timeout=3)
    finally:
        child.kill()
    assert child.returncode == 0
    assert err == b""
    assert out.endswith(b"\x1b[?1049l")


def test_once_prints_one_colour_picture_quickly():
    done = subprocess.run([sys.executable, str(HERE / "main.py"), "--once"],
                          capture_output=True, encoding="utf-8", timeout=2)
    assert done.returncode == 0
    lines = done.stdout.splitlines()
    assert len(lines) == main.ROWS
    assert "\x1b[38;5;" in done.stdout
    assert all(len(ANSI.sub("", line)) == main.WIDTH for line in lines)
