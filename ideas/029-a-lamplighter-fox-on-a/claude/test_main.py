import io
import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def visible(lines):
    return [ANSI.sub("", line) for line in lines]


def test_every_frame_fits_the_terminal():
    for t in range(0, len(main.TIMELINE), 9):
        rows = visible(main.render(t))
        assert len(rows) == 18
        assert all(len(row) == 60 for row in rows)


def test_lamps_light_one_at_a_time_and_stay_lit():
    counts = [lit for _, lit, _ in main.TIMELINE]
    assert counts[0] == 0 and counts[-1] == len(main.LAMPS)
    assert all(b - a in (0, 1) for a, b in zip(counts, counts[1:]))


def test_fox_stops_under_each_lamp_and_walks_off():
    for n, lamp in enumerate(main.LAMPS):
        caught = next(f for f in main.TIMELINE if f[1] == n + 1)
        assert caught == (lamp - main.REACH, n + 1, True)
    assert main.TIMELINE[-1][0] >= main.W


def test_evening_starts_over_with_dark_lamps():
    lamp = main.LAMPS[0]
    again = main.pixels(len(main.TIMELINE))
    assert again[13][lamp] == (66, 76, 112)
    assert main.pixels(main.best_frame())[13][lamp] == (255, 214, 110)


def test_ctrl_c_restores_the_terminal():
    def interrupt(_):
        raise KeyboardInterrupt

    out = io.StringIO()
    main.animate(out=out, sleep=interrupt)
    assert out.getvalue().endswith("\x1b[0m\x1b[?25h\x1b[?1049l")


def test_once_prints_one_colour_picture():
    script = Path(__file__).with_name("main.py")
    done = subprocess.run([sys.executable, str(script), "--once"],
                          capture_output=True, text=True, timeout=2)
    assert done.returncode == 0 and not done.stderr
    assert "\x1b[38;2;" in done.stdout
    rows = visible(done.stdout.splitlines())
    assert len(rows) == 18 and all(len(row) == 60 for row in rows)
