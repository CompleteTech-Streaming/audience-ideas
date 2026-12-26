import io
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import main

SCRIPT = str(Path(__file__).with_name("main.py"))
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_lamps_switch_on_one_after_another():
    assert main.lamp_levels(0) == [0.0] * len(main.LAMPS)
    for i in range(len(main.LAMPS)):
        levels = main.lamp_levels(main.FIRST_ON + main.GAP * i + main.RAMP + 0.01)
        assert levels[:i + 1] == [1.0] * (i + 1)
        assert all(level < 1 for level in levels[i + 1:])


def test_cycle_starts_dark_again():
    assert main.lamp_levels(main.CYCLE) == [0.0] * len(main.LAMPS)


def test_every_frame_fits_the_screen():
    for tenth in range(0, int(main.CYCLE * 20), 7):
        lines = ANSI.sub("", main.render(main.scene(tenth / 10))).split("\n")
        assert len(lines) == main.HEIGHT
        assert {len(line) for line in lines} == {main.WIDTH}


def test_lit_lamp_brightens_its_surroundings():
    column = main.LAMPS[0]
    dark = main.scene(0)[14][column + 3][2]
    lit = main.scene(main.CYCLE - 1)[14][column + 3][2]
    assert sum(lit) > sum(dark)


def test_once_prints_one_colour_picture_quickly():
    result = subprocess.run([sys.executable, SCRIPT, "--once"],
                            capture_output=True, text=True, timeout=2)
    assert result.returncode == 0 and not result.stderr
    assert "\x1b[38;2;" in result.stdout
    assert len(result.stdout.splitlines()) == main.HEIGHT


def test_ctrl_c_ends_cleanly():
    process = subprocess.Popen([sys.executable, SCRIPT],
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    process.stdout.read(100)  # the animation is running
    process.send_signal(signal.SIGINT)
    out, err = process.communicate(timeout=5)
    assert process.returncode == 0 and not err
    assert out.endswith(b"\x1b[?25h\x1b[?1049l")


def test_interrupt_restores_the_terminal(monkeypatch):
    def stop(_):
        raise KeyboardInterrupt
    monkeypatch.setattr(time, "sleep", stop)
    out = io.StringIO()
    main.animate(out)
    assert out.getvalue().endswith("\x1b[?25h\x1b[?1049l")
