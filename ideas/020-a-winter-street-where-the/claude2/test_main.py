import importlib.util
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

spec = importlib.util.spec_from_file_location("street_main", Path(__file__).parent / "main.py")
street = importlib.util.module_from_spec(spec)
spec.loader.exec_module(street)

SCRIPT = str(Path(__file__).parent / "main.py")


def visible(line):
    return re.sub(r"\x1b\[[0-9;?]*[a-zA-Z]", "", line)


def test_lamps_switch_on_one_after_another():
    for index in range(len(street.LAMPS)):
        on = street.FIRST_ON + index * street.STEP + street.RAMP + 0.05
        assert street.lamp_level(index, on) == 1.0
        for later in range(index + 1, len(street.LAMPS)):
            assert street.lamp_level(later, on) == 0.0


def test_lamps_go_out_and_the_cycle_repeats():
    assert all(street.lamp_level(i, street.OFF_AT + street.OFF_FOR + 0.1) == 0 for i in range(5))
    assert street.lamp_level(2, 5.0) == street.lamp_level(2, 5.0 + street.PERIOD)


def test_levels_and_colours_stay_in_range():
    for step in range(0, 200):
        t = step * 0.19
        assert all(0 <= street.lamp_level(i, t) <= 1 for i in range(5))
    for t in (0, 1.2, street.ONCE_TIME, 15, 1000.5):
        pixels = street.render(t)
        assert len(pixels) == street.HEIGHT
        assert all(len(row) == street.WIDTH for row in pixels)
        assert all(0 <= c <= 255 for row in pixels for p in row for c in p)


def test_snow_stays_inside_the_picture():
    for t in (0, 0.5, 99.9, 12345.6):
        assert all(0 <= x < 60 and 0 <= y < 36 for x, y in street.snowflakes(t))


def test_once_prints_a_picture_that_fits():
    done = subprocess.run([sys.executable, SCRIPT, "--once"], capture_output=True,
                          text=True, encoding="utf-8", timeout=2)
    lines = done.stdout.rstrip("\n").split("\n")
    assert done.returncode == 0
    assert len(lines) == 18
    assert all(len(visible(line)) == 60 for line in lines)
    assert "\x1b[38;2;" in done.stdout


def test_ctrl_c_ends_cleanly():
    proc = subprocess.Popen([sys.executable, SCRIPT], stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    proc.stdout.read(1)  # the animation has started
    time.sleep(0.3)
    proc.send_signal(signal.SIGINT)
    out, err = proc.communicate(timeout=5)
    assert proc.returncode == 0
    assert err == b""
    assert out.endswith(b"\x1b[?25h\x1b[?1049l")
