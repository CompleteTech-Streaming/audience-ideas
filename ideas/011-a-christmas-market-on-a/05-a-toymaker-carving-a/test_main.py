import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import main

SCRIPT = str(Path(__file__).with_name("main.py"))
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_every_frame_fits_the_terminal():
    for frame in range(main.CARVE + main.ADMIRE + 5):
        lines = main.render(frame)
        assert len(lines) == 18
        assert all(len(ANSI.sub("", line)) == 60 for line in lines)


def test_sprites_are_rectangular_and_use_known_colours():
    toys = [rows for _, _, rows in main.TOYS]
    for rows in [main.HORSE, main.MAKER, *toys]:
        assert len({len(row) for row in rows}) == 1
        assert set("".join(rows)) - {"."} <= set(main.COLOURS)


def test_carving_never_cuts_the_horse_and_finishes():
    for x, y in main.ORDER:
        assert main.HORSE[y][x] == "."
    assert len(set(main.ORDER)) == sum(row.count(".") for row in main.HORSE)
    assert main.progress(0) == 0
    assert main.progress(main.CARVE) == 1
    assert main.progress(main.CARVE + main.ADMIRE) == 0


def test_once_prints_a_colour_picture_quickly():
    done = subprocess.run([sys.executable, SCRIPT, "--once"],
                          capture_output=True, encoding="utf-8", timeout=2)
    assert done.returncode == 0 and not done.stderr
    assert "\x1b[38;5;" in done.stdout
    assert "WOODEN TOYS" in ANSI.sub("", done.stdout)
    assert len(done.stdout.splitlines()) == 18


def test_ctrl_c_ends_cleanly():
    run = subprocess.Popen([sys.executable, SCRIPT], stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE)
    run.stdout.read(100)              # wait until it is drawing
    time.sleep(0.2)
    run.send_signal(signal.SIGINT)
    out, err = run.communicate(timeout=3)
    assert run.returncode == 0 and not err
    assert out.endswith(b"\x1b[?25h\x1b[?1049l")
