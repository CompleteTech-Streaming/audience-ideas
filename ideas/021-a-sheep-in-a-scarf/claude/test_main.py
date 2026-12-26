import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import main

SCRIPT = str(Path(__file__).with_name("main.py"))
ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def plain(world):
    return [ANSI.sub("", line) for line in main.picture(world).split("\n")]


def test_once_is_a_colour_picture_that_fits():
    run = subprocess.run([sys.executable, SCRIPT, "--once"],
                         capture_output=True, text=True, timeout=2)
    lines = run.stdout.rstrip("\n").split("\n")
    assert run.returncode == 0
    assert "\x1b[38;5;" in run.stdout
    assert len(lines) <= 18
    assert max(len(ANSI.sub("", line)) for line in lines) <= 60
    assert "snowflakes" in run.stdout


def test_a_flake_is_counted_once_when_it_lands():
    world = main.World(seed=1)
    world.flakes = [[5, main.GROUND - 0.1, 0.2, "*"]]
    world.step()
    assert world.count == 1
    assert all(f[1] < main.GROUND for f in world.flakes)
    world.flakes = [[5, 0.0, 0.2, "*"]]
    world.step()
    assert world.count == 1


def test_frame_keeps_its_size_for_a_long_time():
    world = main.World(seed=2)
    for _ in range(3000):
        world.step()
        assert all(0 <= f[0] < main.WIDTH for f in world.flakes)
    lines = plain(world)
    assert len(lines) == main.HEIGHT
    assert all(len(line) == main.WIDTH for line in lines)


def test_big_numbers_stay_inside_the_bubble():
    world = main.World(seed=3)
    for count in (0, 1, 9999):
        world.count = count
        lines = plain(world)
        for row in range(5, 11):
            assert lines[row][31] in "│┤" and lines[row][49] == "│"
    world.count = main.LIMIT - 1
    world.flakes = [[5, main.GROUND - 0.1, 0.2, "*"]]
    world.step()
    assert world.count == 0


def test_one_snowflake_is_singular():
    world = main.World(seed=4)
    world.count = 1
    assert "snowflake " in "".join(plain(world))
    assert "snowflakes" not in "".join(plain(world))


def test_ctrl_c_ends_cleanly():
    run = subprocess.Popen([sys.executable, SCRIPT],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        run.stdout.read(100)  # the animation has started
        time.sleep(0.2)
        run.send_signal(signal.SIGINT)
        out, err = run.communicate(timeout=5)
    finally:
        run.kill()
    assert run.returncode == 0
    assert err == b""
    assert out.endswith(b"\x1b[?25h\x1b[?1049l")
