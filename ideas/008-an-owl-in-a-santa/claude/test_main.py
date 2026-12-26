import io
import re
import time

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def plain(text):
    return ANSI.sub("", text).split("\n")


def test_once_prints_one_coloured_picture_quickly(capsys):
    start = time.monotonic()
    main.main(["--once"])
    out = capsys.readouterr().out
    assert time.monotonic() - start < 2
    assert "\x1b[38;2;" in out
    lines = plain(out.rstrip("\n"))
    assert len(lines) == 18
    assert all(len(line) == 60 for line in lines)
    assert "HOOO!" in "".join(lines) and "(O)" in "".join(lines)


def test_every_frame_keeps_its_size_and_valid_colours():
    for step in range(200):
        canvas = main.frame(step * 0.17)
        assert len(canvas) == main.H
        for row in canvas:
            assert len(row) == main.W
            for char, fg, bg in row:
                assert len(char) == 1
                assert all(0 <= c <= 255 for c in fg + bg)


def test_owl_hoots_and_blinks():
    def text(t):
        return "\n".join(plain(main.render(main.frame(t))))

    assert main.is_hooting(2.2) and not main.is_hooting(0.2)
    assert "◀▶" in text(2.2) and "▼▼" in text(0.2)
    assert main.is_blinking(3.2) and "(O)" not in text(3.2)


def test_small_terminal_is_cropped():
    lines = plain(main.render(main.frame(0), 20, 5))
    assert len(lines) == 5
    assert all(len(line) == 20 for line in lines)


def test_drawing_off_screen_is_ignored():
    canvas = main.frame(0)
    before = [row[:] for row in canvas]
    for x, y in ((-1, 0), (0, -1), (main.W, 0), (0, main.H)):
        main.put(canvas, x, y, "X", (0, 0, 0))
    assert canvas == before


def test_ctrl_c_restores_the_terminal(monkeypatch):
    def interrupt(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", interrupt)
    out = io.StringIO()
    main.animate(out)
    assert out.getvalue().endswith("\x1b[0m\x1b[?25h\x1b[?1049l")
