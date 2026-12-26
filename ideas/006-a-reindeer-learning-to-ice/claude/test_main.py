import io
import re
import time

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def test_once_prints_one_small_colour_picture_quickly(capsys):
    start = time.monotonic()
    main.main(["--once"])
    assert time.monotonic() - start < 2
    out = capsys.readouterr().out
    assert "\x1b[38;5;" in out
    lines = ANSI.sub("", out).splitlines()
    assert len(lines) == main.HEIGHT
    assert all(len(line) == main.WIDTH for line in lines)
    assert "═╧═" in out or "╧" in out


def test_reindeer_stays_whole_and_on_screen_all_cycle():
    for t in range(main.CYCLE):
        art, x, y, _ = main.pose(t)
        assert x >= 0 and x + max(len(row.rstrip()) for row in art) <= main.WIDTH, t
        assert y >= 1 and y + len(art) <= main.HEIGHT - 1, t


def test_every_frame_has_the_right_size():
    for t in range(main.CYCLE):
        rows = main.frame(t).text().split("\n")
        assert len(rows) == main.HEIGHT
        assert all(len(row) == main.WIDTH for row in rows)


def test_lessons_change_in_order_and_loop():
    start = 0
    for name, length, _ in main.LESSONS:
        assert main.lesson_at(start)[0] == name
        assert main.lesson_at(start + length - 1)[0] == name
        start += length
    assert main.lesson_at(main.CYCLE) == main.lesson_at(0)


def test_facing_left_mirrors_the_reindeer():
    left = [main.pose(t) for t in range(main.CYCLE) if main.pose(t)[3]]
    assert left
    assert any("@▄█•█▌" in row for row in left[0][0])


def test_ctrl_c_restores_the_terminal(monkeypatch):
    def interrupt(_):
        raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", interrupt)
    out = io.StringIO()
    main.animate(out)
    assert out.getvalue().endswith("\x1b[0m\x1b[?25h\x1b[?1049l")
