import io
import re
import subprocess
import sys
from pathlib import Path

import main

MAIN = Path(__file__).resolve().parent / "main.py"
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_bounce_stays_between_the_walls():
    for d in range(0, 400):
        for part in (0, 0.25, 0.5, 0.75):
            assert 0 <= main.bounce(d + part) <= main.SPAN


def test_facing_follows_direction_of_travel():
    assert not any(main.facing_left(d) for d in range(0, main.SPAN + 1))
    assert all(main.facing_left(d) for d in range(main.SPAN + 1, 2 * main.SPAN))


def test_hop_arc_rises_to_peak_and_lands():
    heights = [main.hop_height(i / main.HOP_FRAMES) for i in range(main.HOP_FRAMES + 1)]
    assert heights[0] == 0 and heights[-1] == 0
    assert max(heights) == main.PEAK
    assert min(heights) >= 0


def test_landing_frames_are_squashed_on_the_floor():
    for frame in range(3 * main.CYCLE):
        _, height, squashed, landed = main.hop_state(frame)
        assert height >= 0
        if squashed:
            assert height == 0 and landed is not None
        else:
            assert landed is None


def test_sack_stays_inside_the_room():
    for frame in range(4 * main.CYCLE):
        d, height, squashed, _ = main.hop_state(frame)
        x = round(main.bounce(d))
        rows = main.sprite_rows(squashed, main.facing_left(d))
        top = main.GROUND - height - len(rows) + 1
        assert 0 <= x and x + main.SPRITE_W <= main.WIDTH
        assert top >= 0 and main.GROUND - height < main.FLOOR
        assert all(len(row) == main.SPRITE_W for row in rows)


def test_scene_is_60_by_18():
    for frame in range(0, 3 * main.CYCLE, 3):
        lines = main.to_text(main.scene(frame)).split("\n")
        assert len(lines) == main.ROWS
        assert all(len(line) == main.WIDTH for line in lines)


def test_picture_has_sack_toys_and_colour():
    picture = main.to_ansi(main.scene(main.ONCE_FRAME))
    text = ANSI.sub("", picture)
    assert "█" in text and "●" in text and "◆" in text
    assert "\x1b[38;5;130m" in picture


def test_animate_stops_cleanly_on_ctrl_c():
    out = io.StringIO()
    calls = []

    def fake_sleep(_):
        calls.append(1)
        if len(calls) == 3:
            raise KeyboardInterrupt

    main.animate(out, sleep=fake_sleep)
    assert len(calls) == 3
    assert out.getvalue().endswith(main.RESET + main.SHOW + "\n")


def test_animate_draws_requested_number_of_frames():
    out = io.StringIO()
    main.animate(out, frames=4, sleep=lambda _: None)
    assert out.getvalue().count(main.HOME) == 4


def test_once_prints_one_picture(capsys):
    assert main.main(["--once"]) == 0
    lines = capsys.readouterr().out.rstrip("\n").split("\n")
    assert len(lines) == main.ROWS
    assert all(len(ANSI.sub("", line)) <= main.WIDTH for line in lines)


def test_once_runs_as_a_script_and_ends_quickly():
    result = subprocess.run(
        [sys.executable, str(MAIN), "--once"],
        capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 0
    assert "\x1b[38;5;" in result.stdout
    assert len(result.stdout.rstrip("\n").split("\n")) == main.ROWS
