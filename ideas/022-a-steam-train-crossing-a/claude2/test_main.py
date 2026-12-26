import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import main

SCRIPT = str(Path(__file__).with_name("main.py"))
ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def test_once_prints_one_colour_picture_quickly():
    done = subprocess.run([sys.executable, SCRIPT, "--once"], capture_output=True,
                          text=True, encoding="utf-8", timeout=2)
    assert done.returncode == 0
    assert "\x1b[38;2;" in done.stdout
    lines = done.stdout.splitlines()
    assert len(lines) == main.H
    assert all(len(ANSI.sub("", line)) == main.W for line in lines)


def test_ctrl_c_ends_cleanly_and_restores_the_cursor():
    proc = subprocess.Popen([sys.executable, SCRIPT], stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    proc.stdout.read(100)          # it is running and drawing
    time.sleep(0.2)
    proc.send_signal(signal.SIGINT)
    out, err = proc.communicate(timeout=3)
    assert proc.returncode == 0
    assert err == b""
    assert out.endswith(b"\x1b[?25h\n")


def test_every_car_row_lines_up_with_its_colours():
    for chars, keys in main.CARS:
        assert len(chars) == len(keys) == 4
        assert len({len(row) for row in chars}) == 1
        for line, colours in zip(chars, keys):
            assert len(line) == len(colours)
            assert all(k in main.PALETTE or k == " " for k in colours)


def test_train_enters_crosses_and_leaves():
    seen = [main.train_x(t) for t in range(400)]
    assert min(seen) == -main.TRAIN_LEN
    assert max(seen) == main.W - 1
    x = main.train_x(main.ONCE_TICK)
    assert 0 <= x and x + main.TRAIN_LEN <= main.W


def test_snow_stays_on_screen_and_moves():
    for tick in (0, 1, 999, 100000):
        assert all(0 <= x < main.W and 0 <= y < main.H for x, y, _ in main.flakes(tick))
    assert main.flakes(0) != main.flakes(1)


def test_bridge_has_a_solid_deck_and_open_arches():
    deck = main.DECK * 2
    assert all(main.bridge_pixel(x, deck) for x in range(main.W))
    assert main.bridge_pixel(10, deck + 8) is None
    assert main.bridge_pixel(0, deck + 8) is not None


def test_frames_keep_their_size_and_small_terminals_are_clipped():
    for tick in range(0, 300, 17):
        grid = main.frame(tick)
        assert len(grid) == main.H and all(len(row) == main.W for row in grid)
    lines = main.render(main.frame(0), 20, 5)
    assert len(lines) == 5
    assert all(len(ANSI.sub("", line)) == 20 for line in lines)
