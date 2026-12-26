import io
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

import main

MAIN = str(Path(__file__).with_name("main.py"))
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_every_frame_is_exactly_60_by_18():
    for tick in range(200):
        lines = main.render(tick).text().split("\n")
        assert len(lines) == main.HEIGHT
        assert all(len(line) == main.WIDTH for line in lines)


def test_sprite_masks_match_their_art_and_use_known_colours():
    sprites = [main.BEAR] + [player[1] for player in main.PLAYERS]
    for art, mask in sprites:
        assert [len(row) for row in art] == [len(row) for row in mask]
        assert set("".join(mask)) - {" "} <= set(main.COLOURS)


def test_text_off_the_screen_is_clipped():
    canvas = main.Canvas()
    canvas.put(-2, 0, "abcd", "w")
    canvas.put(58, 17, "wxyz", "w")
    canvas.put(0, -1, "no", "w")
    canvas.put(0, 18, "no", "w")
    lines = canvas.text().split("\n")
    assert lines[0].startswith("cd ")
    assert lines[17].endswith(" wx")
    assert "no" not in canvas.text()


def test_baton_follows_the_four_beats():
    frames = [main.render(beat * main.TICKS_PER_BEAT).text() for beat in range(4)]
    tips = []
    for beat, frame in enumerate(frames):
        dx, dy = main.BATON[beat][-1][:2]
        assert frame.split("\n")[main.BEAR_Y + dy][main.BEAR_X + dx] == "*"
        assert f"[{beat + 1}]" in frame
        tips.append((dx, dy))
    assert len(set(tips)) == 4


def test_once_prints_one_coloured_picture_quickly():
    start = time.monotonic()
    result = subprocess.run(
        [sys.executable, MAIN, "--once"],
        capture_output=True, encoding="utf-8", timeout=5,
    )
    assert time.monotonic() - start < 2
    assert result.returncode == 0 and result.stderr == ""
    assert "\x1b[38;5;" in result.stdout
    lines = ANSI.sub("", result.stdout).rstrip("\n").split("\n")
    assert len(lines) <= 18 and all(len(line) <= 60 for line in lines)
    assert "♪" in result.stdout or "♫" in result.stdout


@pytest.mark.parametrize("frames", [0, 3])
def test_ctrl_c_restores_the_terminal(monkeypatch, frames):
    calls = []

    def sleep(_):
        calls.append(1)
        if len(calls) > frames:
            raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", sleep)
    out = io.StringIO()
    main.animate(out)
    assert out.getvalue().endswith("\x1b[0m\x1b[?25h\x1b[?1049l")
