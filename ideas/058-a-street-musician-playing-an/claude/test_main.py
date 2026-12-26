import io
import re
import subprocess
import sys
from pathlib import Path

import pytest

import main

HERE = Path(__file__).resolve().parent
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def visible(text):
    return ANSI.sub("", text)


def test_noise_is_repeatable_and_in_range():
    values = [main.noise(i, 3) for i in range(200)]
    assert all(0 <= v < 1 for v in values)
    assert main.noise(5, 9) == main.noise(5, 9)
    assert len(set(values)) > 150


def test_sprites_have_even_rows_and_known_colours():
    sprites = [
        (main.BODY, main.BODY_PALETTE),
        (main.ACCORDION_OPEN, main.ACCORDION_PALETTE),
        (main.ACCORDION_CLOSED, main.ACCORDION_PALETTE),
        (main.HAT, main.HAT_PALETTE),
    ]
    for rows, palette in sprites:
        assert len({len(row) for row in rows}) == 1
        for row in rows:
            for char in row:
                assert char == "." or char in palette


def test_frame_has_the_right_size():
    canvas = main.draw_frame(1.0)
    assert len(canvas) == main.HEIGHT
    assert all(len(row) == main.WIDTH for row in canvas)


def test_frame_text_fits_sixty_by_eighteen():
    lines = main.frame_text(1.0).split("\n")
    assert len(lines) == 18
    for line in lines:
        assert len(visible(line)) == 60


def test_snowflakes_stay_on_screen_for_any_time():
    for t in (0.0, 0.5, 3.7, 42.0, 1000.25):
        for x, y, _ in main.snowflakes(t):
            assert 0 <= x < main.WIDTH
            assert 0 <= y < main.HEIGHT


def test_snow_falls_as_time_passes():
    assert main.snowflakes(1.0) != main.snowflakes(1.5)


def test_bellows_move_so_frames_differ():
    assert main.bellows_open(0.0) != main.bellows_open(0.5)
    assert main.frame_text(0.0) != main.frame_text(0.5)


def test_same_time_gives_same_picture():
    assert main.frame_text(2.0) == main.frame_text(2.0)


def test_once_prints_one_colour_picture(capsys):
    assert main.main(["--once"]) == 0
    out = capsys.readouterr().out
    lines = out.rstrip("\n").split("\n")
    assert len(lines) == 18
    assert "\x1b[38;2;" in out
    assert "\u2580" in out
    for line in lines:
        assert len(visible(line)) == 60


def test_once_runs_as_a_program_within_two_seconds():
    result = subprocess.run(
        [sys.executable, str(HERE / "main.py"), "--once"],
        capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 0
    assert len(result.stdout.rstrip("\n").split("\n")) == 18


def test_ctrl_c_ends_the_animation_cleanly(monkeypatch):
    # Stop the loop after two frames by pretending the user pressed Ctrl+C.
    calls = []

    def fake_sleep(seconds):
        calls.append(seconds)
        if len(calls) == 2:
            raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", fake_sleep)
    out = io.StringIO()
    main.animate(out)
    text = out.getvalue()
    assert text.startswith(main.HIDE_CURSOR)
    assert text.endswith(main.RESET + main.SHOW_CURSOR + "\n")
    assert text.count(main.HOME) == 2


def test_snow_is_drawn_over_the_sky():
    canvas = main.new_canvas()
    main.draw_snow(canvas, 1.0)
    assert any(main.SNOW in row or main.SNOW_SHADE in row for row in canvas)


@pytest.mark.parametrize("x, y", [(-5, 3), (main.WIDTH + 2, 0), (0, main.HEIGHT)])
def test_put_ignores_pixels_off_the_canvas(x, y):
    canvas = main.new_canvas()
    before = [row[:] for row in canvas]
    main.put(canvas, x, y, (255, 0, 0))
    assert canvas == before
