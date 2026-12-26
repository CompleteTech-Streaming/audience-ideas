import io
import pathlib
import re
import subprocess
import sys

import main

HERE = pathlib.Path(__file__).resolve().parent
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def plain_lines(text):
    return [ANSI.sub("", line) for line in text.split("\n")]


def test_picture_fits_60_by_18():
    lines = plain_lines(main.frame_text(0.0))
    assert len(lines) == 18
    assert all(len(line) == 60 for line in lines)


def test_picture_is_in_colour():
    assert "\x1b[38;5;" in main.frame_text(1.0)
    assert "\x1b[48;5;" in main.frame_text(1.0)


def test_canes_are_rooted_in_the_snow():
    # the stalk sits still at the snow line and only the tip moves
    for x0, height, depth in main.CANES:
        assert main.cane_offset(x0, depth, main.BASE, height, 1.0) == 0


def test_sway_stays_within_its_limit():
    for t in range(0, 100):
        t = t / 10
        for x0, height, depth in main.CANES:
            for y in range(main.BASE - height, main.BASE):
                limit = round(main.SWAY_BY_DEPTH[depth])
                assert abs(main.cane_offset(x0, depth, y, height, t)) <= limit


def test_wind_moves_the_forest():
    assert main.frame_text(0.0) != main.frame_text(2.0)


def test_stripes_use_both_colours():
    grid = main.picture(0.0)
    fg = {cell[1] for row in grid for cell in row}
    assert main.RED in fg
    assert main.WHITE in fg


def test_snow_covers_the_ground():
    grid = main.picture(0.0)
    for y in range(main.SNOW_TOP, main.ROWS):
        assert any(cell[0] in "▄█▓" for cell in grid[y])


def test_snowflakes_stay_in_the_sky():
    for t in (0.0, 1.3, 7.9):
        for x, y, glyph, _ in main.flake_cells(t):
            assert 0 <= x < main.WIDTH
            assert 0 <= y < main.SNOW_TOP


def test_animation_stops_on_ctrl_c():
    calls = []

    def fake_sleep(seconds):
        calls.append(seconds)
        if len(calls) == 3:
            raise KeyboardInterrupt

    out = io.StringIO()
    assert main.animate(out, sleep=fake_sleep) == 0
    text = out.getvalue()
    assert text.count(main.HOME) == 3
    assert text.endswith(main.RESET + main.SHOW + "\n")


def test_animation_draws_requested_frames():
    out = io.StringIO()
    main.animate(out, frames=4, sleep=lambda s: None)
    assert out.getvalue().count(main.HOME) == 4


def test_once_prints_one_picture():
    out = io.StringIO()
    assert main.main(["--once"], out=out) == 0
    lines = plain_lines(out.getvalue().rstrip("\n"))
    assert len(lines) == 18
    assert all(len(line) == 60 for line in lines)
    assert "\x1b[38;5;" in out.getvalue()


def test_once_runs_as_a_script_in_time():
    result = subprocess.run(
        [sys.executable, str(HERE / "main.py"), "--once"],
        capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 0
    lines = plain_lines(result.stdout.rstrip("\n"))
    assert len(lines) == 18
    assert all(len(line) <= 60 for line in lines)
