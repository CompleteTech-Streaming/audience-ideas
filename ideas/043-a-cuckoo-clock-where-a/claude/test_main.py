import importlib.util
import io
import os
import re
import subprocess
import sys
import time

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("cuckoo_main", os.path.join(HERE, "main.py"))
main = importlib.util.module_from_spec(spec)
spec.loader.exec_module(main)

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
REINDEER_COLOUR_SET = set(main.REINDEER_COLOURS.values())


def visible(line):
    return ANSI.sub("", line)


def count_colour(grid, colour):
    return sum(1 for row in grid for _, c in row if c == colour)


def test_once_prints_one_coloured_picture_quickly(capsys):
    started = time.monotonic()
    assert main.main(["--once"]) == 0
    assert time.monotonic() - started < 2
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == main.HEIGHT
    assert all(len(visible(line)) == main.WIDTH for line in lines)
    assert all("\x1b[38;2;" in line for line in lines)


def test_once_runs_as_a_real_program_and_ends_quickly():
    script = os.path.join(HERE, "main.py")
    started = time.monotonic()
    result = subprocess.run([sys.executable, script, "--once"],
                            capture_output=True, text=True, timeout=10)
    assert time.monotonic() - started < 2
    assert result.returncode == 0
    lines = result.stdout.splitlines()
    assert len(lines) == main.HEIGHT
    assert all(len(visible(line)) <= main.WIDTH for line in lines)


@pytest.mark.parametrize("hour,minute,second", [(0, 0, 0), (1, 7, 3), (11, 59, 59), (12, 30, 0), (23, 0, 1)])
def test_every_frame_has_the_right_size_and_valid_colours(hour, minute, second):
    for pop in (0.0, 0.4, 1.0):
        grid = main.render(hour, minute, second, pop=pop, coos=3, snow_t=12.5)
        assert len(grid) == main.HEIGHT
        for row in grid:
            assert len(row) == main.WIDTH
            for char, colour in row:
                assert len(char) == 1
                if colour is not None:
                    assert all(0 <= c <= 255 for c in colour)


def test_rendering_is_repeatable():
    first = main.render(3, 15, 9, pop=0.6, coos=3, snow_t=4.2)
    second = main.render(3, 15, 9, pop=0.6, coos=3, snow_t=4.2)
    assert first == second


def test_reindeer_is_hidden_before_it_pops_and_out_at_full_pop():
    hidden = main.render(3, 0, 0, pop=0.0)
    out = main.render(3, 0, 0, pop=1.0)
    assert count_colour(hidden, main.REINDEER_COLOURS["n"]) == 0
    assert count_colour(out, main.REINDEER_COLOURS["n"]) == 1
    # Nothing of the reindeer shows below the ledge.
    for y in range(main.LEDGE_ROW, main.HEIGHT):
        assert all(c not in REINDEER_COLOUR_SET for _, c in out[y])


def test_pop_curve_rises_holds_and_falls_back():
    assert main.pop_amount(None) == 0
    assert main.pop_amount(-0.1) == 0
    assert main.pop_amount(main.STRIKE_SECONDS) == 0
    assert main.pop_amount(0) == 0
    assert main.pop_amount(1.2) == 1.0
    assert main.pop_amount(2.0) == 1.0
    rising = [main.pop_amount(t / 100) for t in range(0, 120)]
    assert rising == sorted(rising)
    falling = [main.pop_amount(2.8 + t / 100) for t in range(0, 120)]
    assert falling == sorted(falling, reverse=True)
    assert all(0 <= main.pop_amount(t / 50) <= 1 for t in range(0, 300))


@pytest.mark.parametrize("hour,count", [(0, 12), (1, 1), (6, 6), (12, 12), (13, 1), (23, 11)])
def test_calls_match_the_hour(hour, count):
    assert main.calls_for(hour) == count


def test_hands_point_at_twelve_and_three():
    noon = main.render(12, 0, 0)
    hand_cells = [(x, y) for y, row in enumerate(noon) for x, (c, col) in enumerate(row) if col == main.HAND]
    # At 12:00 both hands point straight up from the face centre.
    centre_x = main.HOUSE_X + main.FACE_X
    assert hand_cells and all(x == centre_x for x, _ in hand_cells)
    assert all(y < main.FACE_Y for _, y in hand_cells)

    # At 3:00 the hour hand points right, and the minute hand still points up.
    three = main.render(3, 0, 0)
    hand_cells = [(x, y) for y, row in enumerate(three) for x, (c, col) in enumerate(row) if col == main.HAND]
    assert any(x > centre_x and y == main.FACE_Y for x, y in hand_cells)
    assert any(x == centre_x and y < main.FACE_Y for x, y in hand_cells)


def test_clock_strikes_when_the_hour_changes():
    start = 1_000_000.0
    clock = main.Cuckoo(start, speed=1.0)
    local_hour = time.localtime(start).tm_hour
    # Move forward to just before the next hour, then across it.
    seconds_to_next = 3600 - (time.localtime(start).tm_min * 60 + time.localtime(start).tm_sec) % 3600
    clock.frame(start)
    before = clock.frame(start + seconds_to_next - 1)
    assert clock.strike_at is None
    assert count_colour(before, main.REINDEER_COLOURS["n"]) == 0
    crossed = start + seconds_to_next + 0.5
    clock.frame(crossed)
    assert clock.strike_at == pytest.approx(crossed)
    assert clock.strike_hour == (local_hour + 1) % 24
    early = clock.frame(crossed + 0.5)
    assert count_colour(early, main.REINDEER_COLOURS["a"]) > 0   # antlers start to rise
    # Once the reindeer is fully out (about 1.2 seconds in), its nose shows.
    during = clock.frame(crossed + 2.0)
    assert count_colour(during, main.REINDEER_COLOURS["n"]) == 1
    after = clock.frame(crossed + main.STRIKE_SECONDS + 0.1)
    assert count_colour(after, main.REINDEER_COLOURS["n"]) == 0


def test_animation_stops_cleanly_on_ctrl_c():
    calls = {"n": 0}

    def fake_sleep(_):
        calls["n"] += 1
        if calls["n"] == 3:
            raise KeyboardInterrupt

    out = io.StringIO()
    assert main.run_animation(out=out, sleep=fake_sleep) == 0
    text = out.getvalue()
    assert calls["n"] == 3
    assert text.endswith(main.RESET + main.SHOW_CURSOR + main.CLEAR + main.HOME)
    assert main.HIDE_CURSOR in text


def test_fast_mode_strikes_when_the_simulated_hour_turns():
    clock = main.Cuckoo(0.0, speed=main.FAST_SPEED)
    clock.origin = 3600 - 2 * main.FAST_SPEED   # two real seconds before the hour
    clock.frame(0.0)
    assert clock.strike_at is None
    clock.frame(2.0)
    assert clock.strike_at == pytest.approx(2.0)
