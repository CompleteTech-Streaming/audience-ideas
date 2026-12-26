import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import main

SCRIPT = str(Path(__file__).with_name("main.py"))
ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def plain(text):
    return ANSI.sub("", text).split("\n")


def test_every_frame_fits_the_screen():
    for t in range(0, 300):
        lines = plain(main.render(t))
        assert len(lines) == main.HEIGHT
        assert all(len(line) == main.WIDTH for line in lines)


def test_delivered_matches_counting_parcels_one_by_one():
    for t in range(0, 400):
        slow = [0, 0, 0]
        for i in range(40):
            if main.fall_age(i, t) >= main.FALL:
                slow[main.destination(i)] += 1
        assert main.delivered(t) == slow, t


def test_nothing_delivered_at_the_start():
    assert main.delivered(0) == [0, 0, 0]


def test_parcel_is_stamped_only_after_the_press():
    def ticks(centre):
        return centre + main.PARCEL_W // 2

    before = plain(main.render(ticks(main.PRESS_X - 1)))
    after = plain(main.render(ticks(main.PRESS_X)))
    assert "✓" not in before[main.BELT_Y - 3]
    assert "✓" in after[main.BELT_Y - 3]


def test_trap_door_opens_under_a_falling_parcel():
    name, x = main.BINS[0]
    t = x + main.PARCEL_W // 2            # parcel 0 is right over its bin
    assert main.fall_age(0, t) == 0
    assert main.scene(t)[main.BELT_Y + 1][x][0] != "━"
    closed = main.scene(t - 1)[main.BELT_Y][x - 3:x + 3]
    assert all(ch in "━┿" for ch, _, _ in closed)


def test_once_prints_one_colour_picture_quickly():
    done = subprocess.run([sys.executable, SCRIPT, "--once"],
                          capture_output=True, text=True, timeout=2)
    assert done.returncode == 0 and done.stderr == ""
    assert "\x1b[38;5;" in done.stdout
    lines = plain(done.stdout.rstrip("\n"))
    assert len(lines) <= 18 and max(map(len, lines)) <= 60
    assert "THE LITTLE POST OFFICE" in lines[0]


def test_ctrl_c_ends_the_animation_cleanly():
    proc = subprocess.Popen([sys.executable, SCRIPT],
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    first = os.read(proc.stdout.fileno(), 10)   # it is up and drawing
    time.sleep(0.2)
    proc.send_signal(signal.SIGINT)
    out, err = proc.communicate(timeout=5)
    assert proc.returncode == 0 and err == b""
    assert (first + out).endswith(b"\x1b[?25h\x1b[?1049l")
