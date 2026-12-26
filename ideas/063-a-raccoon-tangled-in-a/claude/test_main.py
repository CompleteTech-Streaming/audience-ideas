import io
import re
import subprocess
import sys
import time
from pathlib import Path

import main

HERE = Path(__file__).resolve().parent
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def strip(text):
    return ANSI.sub("", text)


def test_every_frame_fits_60_by_18():
    for frame in range(0, 100, 7):
        lines = main.plain_lines(frame)
        assert len(lines) == main.HEIGHT
        assert all(len(line) == main.WIDTH for line in lines)


def test_raccoon_and_lights_are_drawn():
    text = "\n".join(main.plain_lines(main.ONCE_FRAME))
    assert "##" in text  # the raccoon's mask
    assert "*" in text  # bulbs
    assert "~" in text  # the cable
    assert "Help!" in text


def test_lights_change_between_frames():
    assert main.frame_lines(1) != main.frame_lines(2)
    assert main.plain_lines(0) != main.plain_lines(3)


def test_eyes_blink_closed_for_a_moment():
    open_grid = main.build_grid(main.ONCE_FRAME)
    closed_grid = main.build_grid(0)
    eye_x = main.RACCOON_X + main.RACCOON[2].index("o")
    eye_y = main.RACCOON_Y + 2
    assert open_grid[eye_y][eye_x][0] == "o"
    assert closed_grid[eye_y][eye_x][0] == "-"


def test_picture_is_in_colour():
    lines = main.frame_lines(main.ONCE_FRAME)
    assert any("\x1b[93m" in line for line in lines)
    assert all(line.endswith(main.RESET) for line in lines)


def test_once_prints_one_coloured_picture():
    out = io.StringIO()
    assert main.main(["--once"], out=out) == 0
    text = out.getvalue()
    lines = text.splitlines()
    assert len(lines) == main.HEIGHT
    assert all(len(strip(line)) <= main.WIDTH for line in lines)
    assert "\x1b[" in text


def test_once_runs_as_a_program_within_two_seconds():
    start = time.monotonic()
    done = subprocess.run(
        [sys.executable, str(HERE / "main.py"), "--once"],
        capture_output=True,
        text=True,
        timeout=10,
    )
    elapsed = time.monotonic() - start
    assert done.returncode == 0
    assert elapsed < 2
    assert len(done.stdout.splitlines()) == main.HEIGHT


def test_animation_stops_after_a_few_frames():
    out = io.StringIO()
    main.animate(out, frames=3, delay=0)
    assert out.getvalue().endswith(main.SHOW_CURSOR + f"\033[{main.HEIGHT + 1};1H")


def test_ctrl_c_ends_the_animation_cleanly():
    class CtrlC(io.StringIO):
        calls = 0

        def write(self, text):
            CtrlC.calls += 1
            if CtrlC.calls == 3:
                raise KeyboardInterrupt
            return super().write(text)

    out = CtrlC()
    main.animate(out, delay=0)  # returns normally instead of raising
    assert main.SHOW_CURSOR in out.getvalue()


def test_unknown_option_is_refused():
    out = io.StringIO()
    assert main.main(["--nope"], out=out) == 2
    assert "usage" in out.getvalue()
