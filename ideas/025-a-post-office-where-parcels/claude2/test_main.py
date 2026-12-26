import importlib.util
import os
import re
import signal
import subprocess
import sys
import time

import pytest


HERE = os.path.dirname(os.path.abspath(__file__))
MAIN = os.path.join(HERE, "main.py")
# Load by path: every idea folder has its own main.py.
spec = importlib.util.spec_from_file_location("post_office_main", MAIN)
main = importlib.util.module_from_spec(spec)
spec.loader.exec_module(main)

ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def world_with(kind, chute):
    """A world holding one parcel of `kind`, right at `chute`."""
    world = main.World(seed=1)
    world.idle = 0
    world.parcels = [main.Parcel(kind, main.BINS[chute] - 3)]
    return world


@pytest.mark.parametrize("chute", [0, 1, 2])
def test_right_chute_delivers_once(chute):
    world = world_with(chute, chute)
    assert world.push(chute)
    assert not world.push(chute)  # it is already falling
    for _ in range(main.FALL_STEPS):
        world.step()
    assert world.counts[chute] == 1 and sum(world.counts) == 1
    assert world.streak == 1


def test_wrong_chute_keeps_parcel_on_belt():
    world = world_with(0, 1)
    world.streak = 4
    assert not world.push(1)
    assert world.parcels[0].fall == 0
    assert world.streak == 0 and "chute 1" in world.message


@pytest.mark.parametrize("offset, hit", [(-4, False), (-3, True),
                                         (3, True), (4, False)])
def test_chute_reach(offset, hit):
    world = world_with(1, 1)
    world.parcels[0].x += offset
    assert world.push(1) is hit


def test_unsorted_parcel_goes_to_cart():
    world = world_with(2, 2)
    world.parcels[0].x = main.BELT_END - 1
    world.step()
    assert world.missed == 1 and sum(world.counts) == 0


def test_helper_never_misses_and_parcels_never_overlap():
    world = main.World(seed=3)
    for _ in range(3000):
        world.step()
        xs = sorted(p.x for p in world.parcels if not p.fall)
        assert all(b - a >= main.PARCEL_W for a, b in zip(xs, xs[1:]))
    assert world.missed == 0 and min(world.counts) > 0


def test_keys_take_over_then_helper_returns():
    world = main.World(seed=1)
    assert world.auto
    world.key("x")
    assert world.auto
    world.key("2")
    assert not world.auto
    for _ in range(main.IDLE_TICKS):
        world.step()
    assert world.auto


def test_picture_fits_even_with_big_counts():
    world = main.World(seed=2)
    world.counts = [123456, 99999, 1000]
    world.missed = 12345
    world.message = "x" * 200
    lines = main.render(world).lines(ansi=False)
    assert len(lines) == main.H and {len(line) for line in lines} == {main.W}
    assert "keys 1 2 3" in lines[-1]


def test_once_prints_a_coloured_picture_quickly():
    done = subprocess.run([sys.executable, MAIN, "--once"],
                          capture_output=True, text=True, timeout=2,
                          encoding="utf-8")
    lines = done.stdout.splitlines()
    assert done.returncode == 0 and done.stderr == ""
    assert "\x1b[38;5;" in done.stdout
    assert len(lines) <= 18
    assert max(len(ANSI.sub("", line)) for line in lines) <= 60
    assert "THE LITTLE POST OFFICE" in done.stdout


@pytest.mark.skipif(os.name != "posix", reason="needs POSIX signals")
def test_ctrl_c_ends_cleanly():
    run = subprocess.Popen([sys.executable, "-u", MAIN], text=True,
                           encoding="utf-8", stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        assert run.stdout.read(8)  # it is up and drawing
        time.sleep(0.3)
        run.send_signal(signal.SIGINT)
        out, err = run.communicate(timeout=3)
    finally:
        run.kill()
    assert run.returncode == 0 and err == ""
    assert "\x1b[?25h\x1b[?1049l" in out
