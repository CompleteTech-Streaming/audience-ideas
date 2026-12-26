import io
import itertools
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import main

ANSI = re.compile(r"\033\[[0-9;?]*[a-zA-Z]")


def plain(grid):
    return ["".join(cell[0] for cell in row) for row in grid]


def test_pieces_stay_on_screen_above_caption():
    for name, make in main.PIECES:
        cells = make()
        assert cells, name
        for x, y, ch, _, _ in cells:
            assert 0 <= x < main.WIDTH and 0 <= y < 16, (name, x, y)
            assert len(ch) == 1
            assert unicodedata.east_asian_width(ch) not in "WF", (name, ch)


def test_every_piece_changes_the_picture():
    for n in range(len(main.PIECES)):
        before = main.render(n)[:16]
        assert before != main.render(n + 1)[:16], main.PIECES[n][0]


def test_piece_appears_gradually_and_inputs_are_clamped():
    half = main.render(0, 0.5)[:16]
    assert half not in (main.render(0)[:16], main.render(1)[:16])
    assert main.render(-3) == main.render(0)
    assert main.render(99) == main.render(len(main.PIECES))
    assert main.render(0, 7.0)[:16] == main.render(1)[:16]


def test_frames_finish_then_start_over():
    seen = [d for d, _, _ in itertools.islice(main.frames(), 600)]
    end = seen.index(len(main.PIECES))
    assert 0 in seen[end:]


def test_caption_fits():
    for n in range(len(main.PIECES) + 1):
        caption = plain(main.render(n))[16]
        assert len(caption) == main.WIDTH
        assert caption[0] == " " and caption[-1] == " "


def test_ctrl_c_restores_terminal(monkeypatch):
    def interrupt(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", interrupt)
    monkeypatch.setattr(main.signal, "signal", lambda *a: None)
    out = io.StringIO()
    main.animate(out)
    assert out.getvalue().endswith("\033[?7h\033[?25h\033[?1049l")


def test_once():
    run = subprocess.run(
        [sys.executable, str(Path(main.__file__)), "--once"],
        capture_output=True, text=True, timeout=2, check=True)
    lines = run.stdout.splitlines()
    assert len(lines) <= 18
    assert all(len(ANSI.sub("", line)) == 60 for line in lines)
    assert "\033[38;5;" in run.stdout
    assert "Merry Christmas" in run.stdout
