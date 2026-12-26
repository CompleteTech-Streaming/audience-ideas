import io
import re
import subprocess
import sys
from pathlib import Path

import main

HERE = Path(__file__).resolve().parent
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def cell_styles(grid):
    return {style for row in grid for _, style in row}


def test_frame_has_terminal_size():
    grid = main.build_frame(1.0)
    assert len(grid) == main.HEIGHT == 18
    assert all(len(row) == main.WIDTH == 60 for row in grid)


def test_plain_lines_fit_terminal():
    for t in (0.0, 2.5, 4.4, 8.9):
        for line in main.plain_lines(main.build_frame(t)):
            assert len(line) <= 60


def test_moon_and_rocket_are_drawn():
    grid = main.build_frame(main.PERIOD * main.ONCE_PROGRESS)
    styles = cell_styles(grid)
    assert "47" in styles            # moon
    assert "100" in styles           # craters
    chars = {ch for row in grid for ch, _ in row}
    assert ">" in chars              # nose tip
    assert "@" in chars              # bow


def test_wrapping_paper_pattern_uses_several_colours():
    grid = main.new_grid()
    main.draw_rocket(grid, 20, 10, 0.0)
    styles = cell_styles(grid)
    assert {"41", "42", "43", "103"} <= styles


def test_rocket_flies_left_to_right_and_wraps():
    xs = [main.rocket_position(t)[0] for t in (0.0, 3.0, 6.0, 8.9)]
    assert xs == sorted(xs)
    assert xs[0] < 0 < xs[-1]
    x_after_wrap, _, _ = main.rocket_position(main.PERIOD + 0.1)
    assert x_after_wrap < 0


def test_rocket_bobs_within_rows():
    for t in range(0, 40):
        _, y, _ = main.rocket_position(t / 4)
        assert 12 <= y <= 14


def test_stars_stay_out_of_caption_row():
    for x, y, _ in main.STARS:
        assert 0 <= x < main.WIDTH
        assert 0 <= y < main.HEIGHT - 1


def test_once_prints_one_picture_in_colour():
    result = subprocess.run(
        [sys.executable, str(HERE / "main.py"), "--once"],
        capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 0
    lines = result.stdout.rstrip("\n").split("\n")
    assert len(lines) == 18
    for line in lines:
        assert len(ANSI.sub("", line)) == 60
    assert "\x1b[" in result.stdout


def test_once_text_matches_build_frame():
    text = main.once_text()
    assert len(text.split("\n")) == 18
    assert ANSI.sub("", text).count("Wrapping-paper") == 1


def test_animation_stops_after_given_frames():
    out = io.StringIO()
    code = main.animate(out=out, frames=3, sleep=lambda s: None)
    assert code == 0
    assert out.getvalue().count(main.HOME) == 3
    assert out.getvalue().endswith(main.SHOW_CURSOR + "\nHappy holidays!\n")


def test_ctrl_c_ends_cleanly_and_restores_cursor():
    calls = []

    def fake_sleep(seconds):
        calls.append(seconds)
        if len(calls) == 2:
            raise KeyboardInterrupt

    out = io.StringIO()
    code = main.animate(out=out, sleep=fake_sleep)
    assert code == 0
    assert len(calls) == 2
    assert main.SHOW_CURSOR in out.getvalue()
    assert out.getvalue().endswith(main.RESET + main.SHOW_CURSOR + "\nHappy holidays!\n")


def test_main_with_once_does_not_animate(capsys):
    assert main.main(["--once"]) == 0
    printed = capsys.readouterr().out
    assert printed.count("\n") == 18
