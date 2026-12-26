import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import main  # noqa: E402

SCRIPT = str(Path(__file__).with_name("main.py"))
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
FRAMES = range(main.CYCLE)


def test_every_frame_fits_the_terminal():
    for t in FRAMES:
        grid = main.render(t)
        assert len(grid) == main.H == 18
        assert all(len(row) == main.W == 60 for row in grid)
        assert all(len(cell[0]) == 1 for row in grid for cell in row)


def test_sprite_rows_match_their_colour_keys():
    for art, keys in main.SPRITE:
        assert len(art) == len(keys) == main.SPRITE_W
        assert all(k == " " or k in main.COLOURS for k in keys)


def test_squirrel_never_leaves_the_top():
    for t in FRAMES:
        assert all(y >= 0 for _, y, _, _ in main.sprite_cells(t)), t


def test_jump_clears_the_chimney():
    chimney = range(main.CHIMNEY_X - 1, main.CHIMNEY_X + main.CHIMNEY_W + 1)
    for t in FRAMES:
        cells = main.ski_cells(t) + [(x, y) for x, y, _, _ in main.sprite_cells(t)]
        hits = [(x, y) for x, y in cells if x in chimney and y >= main.CHIMNEY_TOP - 1]
        assert not hits, (t, hits)


def test_skis_follow_the_slope_downhill():
    assert main.roof_y(0) < main.roof_y(main.W - 1)
    heights = [y for _, y in main.ski_cells(14)]
    assert heights == sorted(heights) and heights[0] < heights[-1]


def test_once_prints_one_colour_picture_quickly():
    run = subprocess.run([sys.executable, SCRIPT, "--once"], capture_output=True,
                         text=True, encoding="utf-8", timeout=2)
    assert run.returncode == 0 and not run.stderr
    assert "\x1b[38;5;" in run.stdout
    lines = ANSI.sub("", run.stdout).splitlines()
    assert len(lines) == 18 and all(len(line) == 60 for line in lines)
    assert "WHEEEE" in run.stdout


@pytest.mark.skipif(os.name != "posix", reason="needs POSIX signals")
def test_ctrl_c_restores_the_terminal():
    proc = subprocess.Popen([sys.executable, SCRIPT], stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    try:
        first = proc.stdout.read(100)  # the animation has started
        time.sleep(0.2)
        proc.send_signal(signal.SIGINT)
        out, err = proc.communicate(timeout=3)
    finally:
        proc.kill()
    assert proc.returncode == 0 and not err
    assert (first + out).endswith(b"\x1b[?25h\x1b[?1049l")
