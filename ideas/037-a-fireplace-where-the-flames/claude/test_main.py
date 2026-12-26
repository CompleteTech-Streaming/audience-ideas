import io
import random
import re
import subprocess
import sys
from pathlib import Path

import main

MAIN = Path(__file__).resolve().parent / "main.py"
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def visible(line: str) -> str:
    return ANSI.sub("", line)


def test_glyphs_are_three_by_five():
    for ch, rows in main.GLYPHS.items():
        assert len(rows) == main.GLYPH_H, ch
        assert all(len(row) == 3 for row in rows), ch


def test_message_fits_the_band_and_screen():
    cells = main.MESSAGE_CELLS
    assert cells, "the message should draw something"
    for x, y in cells:
        assert 0 <= x < main.WIDTH
        assert main.TEXT_TOP <= y < main.TEXT_TOP + main.GLYPH_H
        assert y < main.FIRE_H


def test_every_letter_has_pixels():
    letters = set(main.MESSAGE_CELLS.values())
    assert len(letters) == len([c for c in main.TEXT if c != " "]) == main.LETTERS


def test_letters_catch_fire_one_at_a_time():
    fire = main.Fire(random.Random(1))
    assert fire.lit_letters() == 1
    fire.frame = main.LETTER_EVERY * 3
    assert fire.lit_letters() == 4
    fire.frame = main.LETTERS * main.LETTER_EVERY + 10
    assert fire.lit_letters() == main.LETTERS


def test_heat_stays_in_range():
    fire = main.Fire(random.Random(2))
    for _ in range(300):
        fire.tick()
        for row in fire.heat:
            assert all(0 <= v <= main.MAX_HEAT for v in row)


def test_rows_fit_the_screen():
    fire = main.Fire(random.Random(3))
    for _ in range(20):
        fire.tick()
    rows = fire.rows()
    assert len(rows) == main.HEIGHT
    for line in rows:
        assert len(visible(line)) == main.WIDTH


def test_once_prints_one_picture():
    out = io.StringIO()
    assert main.main(["--once"], out=out) == 0
    lines = out.getvalue().rstrip("\n").split("\n")
    assert len(lines) == main.HEIGHT
    assert all(len(visible(line)) <= main.WIDTH for line in lines)
    assert "\x1b[" in out.getvalue()


def test_once_is_repeatable():
    first, second = io.StringIO(), io.StringIO()
    main.once(first)
    main.once(second)
    assert first.getvalue() == second.getvalue()


def test_once_runs_as_a_script():
    result = subprocess.run(
        [sys.executable, str(MAIN), "--once"],
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0
    assert len(result.stdout.rstrip("\n").split("\n")) == main.HEIGHT


def test_ctrl_c_ends_animation_and_restores_cursor():
    calls = []

    def fake_sleep(_seconds):
        calls.append(1)
        if len(calls) == 3:
            raise KeyboardInterrupt

    out = io.StringIO()
    main.animate(main.Fire(random.Random(4)), out, sleep=fake_sleep)
    assert len(calls) == 3
    assert out.getvalue().endswith(main.SHOW_CURSOR + "\n")
