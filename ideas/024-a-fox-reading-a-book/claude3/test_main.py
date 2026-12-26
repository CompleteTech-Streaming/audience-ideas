import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import main  # noqa: E402

MAIN = str(Path(__file__).with_name("main.py"))
ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


@pytest.mark.parametrize("t", [0, 1.0, 3.5, 4.8, 6.01, 6.99, 59.9, 86400.5])
def test_every_frame_is_a_full_picture_with_valid_colours(t):
    px = main.frame(t)
    assert len(px) == main.HEIGHT
    assert all(len(row) == main.WIDTH for row in px)
    assert all(0 <= v <= 255 for row in px for c in row for v in c)


def test_sprites_are_rectangular_and_use_known_colours():
    for art in (main.FOX, main.TAIL):
        assert len({len(line) for line in art}) == 1
        assert set("".join(art)) <= set(main.PALETTE) | {"."}


def test_mix_clamps():
    assert main.mix((0, 0, 0), (10, 10, 10), 5) == (10, 10, 10)
    assert main.mix((0, 0, 0), (10, 10, 10), -5) == (0, 0, 0)


@pytest.mark.parametrize("columns,rows", [(60, 18), (20, 5), (200, 90), (0, 0)])
def test_render_fits_the_terminal(columns, rows):
    lines = main.render(main.frame(0), columns, rows)
    assert len(lines) == min(rows, 18)
    assert all(len(ANSI.sub("", line)) == min(columns, 60) for line in lines)


def test_picture_moves_but_is_repeatable():
    assert main.frame(1.0) == main.frame(1.0)
    assert main.frame(1.0) != main.frame(1.5)


def test_once_prints_one_colour_picture_quickly():
    done = subprocess.run([sys.executable, MAIN, "--once"], timeout=2,
                          capture_output=True, encoding="utf-8", check=True)
    lines = done.stdout.splitlines()
    assert len(lines) == 18
    assert all(len(ANSI.sub("", line)) == 60 for line in lines)
    assert "\x1b[38;2;" in done.stdout
    assert done.stderr == ""


def test_ctrl_c_restores_the_terminal(monkeypatch, capsys):
    def interrupt(seconds):
        raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", interrupt)
    monkeypatch.setattr(main.signal, "signal", lambda *a: None)
    monkeypatch.setattr(main.sys.stdout, "reconfigure",
                        lambda **k: None, raising=False)
    main.main([])
    out = capsys.readouterr().out
    assert out.endswith("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
