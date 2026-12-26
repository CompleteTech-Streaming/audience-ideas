import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import main  # noqa: E402

MAIN = str(Path(__file__).with_name("main.py"))
ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def text(t):
    return ANSI.sub("", main.render(main.frame(t)))


def test_once_prints_one_colour_picture_quickly():
    done = subprocess.run([sys.executable, MAIN, "--once"], capture_output=True,
                          text=True, timeout=2, check=True)
    assert "\x1b[38;5;" in done.stdout
    lines = ANSI.sub("", done.stdout).splitlines()
    assert len(lines) == main.HEIGHT
    assert all(len(line) == main.WIDTH for line in lines)
    assert "SNOWFLAKE POST" in done.stdout and "tok!" in done.stdout


def test_every_frame_keeps_its_size():
    for t in range(0, 400):
        lines = text(t).splitlines()
        assert len(lines) == 18 and {len(line) for line in lines} == {60}


def test_sack_counts_match_the_parcels_that_landed():
    for t in range(0, 600):
        for kind in range(3):
            landed = sum(main.kind_of(i) == kind and main.drop_tick(i) + main.FALL <= t
                         for i in range(60))
            assert main.sorted_count(t, kind) == landed


def test_every_parcel_falls_only_through_its_own_trapdoor():
    fell = set()
    for t in range(600):
        for i, x, fallen in main.parcels(t):
            if fallen:
                assert x == main.CHUTES[main.kind_of(i)]
                fell.add(i)
    assert set(range(40)) <= fell


def test_parcels_on_the_belt_never_overlap():
    for t in range(600):
        columns = sorted(x for _, x, fallen in main.parcels(t) if not fallen)
        assert all(b - a >= 7 for a, b in zip(columns, columns[1:]))


def test_symbol_is_hidden_until_the_stamp():
    for x, shown in ((main.STAMP_X - 1, "?"), (main.STAMP_X, "★")):
        assert text(x + 2).splitlines()[8][x] == shown


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX signals")
def test_ctrl_c_ends_cleanly():
    run = subprocess.Popen([sys.executable, MAIN], stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE)
    assert run.stdout.read(8)        # it has started drawing
    time.sleep(0.2)
    run.send_signal(signal.SIGINT)
    out, err = run.communicate(timeout=3)
    assert run.returncode == 0 and not err
    assert out.endswith(b"\x1b[?25h\x1b[?1049l")
