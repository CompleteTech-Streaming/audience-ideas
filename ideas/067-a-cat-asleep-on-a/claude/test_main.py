import io
import re
import time

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def plain(t):
    return main.to_lines(main.scene(t), color=False)


def test_picture_is_60_by_18():
    lines = plain(0)
    assert len(lines) == main.HEIGHT == 18
    assert all(len(line) == main.WIDTH == 60 for line in lines)


def test_plain_lines_have_no_escape_codes():
    assert all(not ANSI.search(line) for line in plain(7))


def test_snow_stays_inside_the_window_and_falls():
    for t in range(0, 400, 7):
        for x, y, char in main.snow_cells(t):
            assert main.WIN_L < x < main.WIN_R, (t, x)
            assert main.FALL_TOP <= y <= main.FALL_BOTTOM, (t, y)
    assert list(main.snow_cells(0)) != list(main.snow_cells(1))


def test_cat_sits_on_the_radiator():
    c = main.scene(0)
    # The cat's lowest row sits directly above the radiator's top cap.
    cat_bottom = [c.cells[main.RAD_TOP - 1][x][0] for x in range(main.CAT_X, main.CAT_X + main.CAT_WIDTH)]
    assert any(ch == "(" for ch in cat_bottom)
    assert all(c.cells[main.RAD_TOP][x][0] == "▄"
               for x in range(main.RAD_X0, main.RAD_X1 + 1))


def test_animation_changes_between_frames():
    assert plain(0) != plain(5)


def test_radiator_is_coloured_warm():
    colours = {sgr for row in main.scene(0).cells for _, sgr in row}
    assert main.RAD_HOT in colours
    assert main.CAT in colours


def test_once_prints_one_coloured_picture_quickly(capsys):
    started = time.monotonic()
    assert main.main(["--once"]) == 0
    assert time.monotonic() - started < 2
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == main.HEIGHT
    assert all(len(ANSI.sub("", line)) == main.WIDTH for line in lines)
    assert any("\x1b[" in line for line in lines)


def test_play_restores_the_cursor_after_ctrl_c(monkeypatch):
    calls = []

    def fake_sleep(seconds):
        calls.append(seconds)
        if len(calls) == 3:
            raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", fake_sleep)
    out = io.StringIO()
    main.play(out=out, fps=100)  # must return, not raise
    text = out.getvalue()
    assert text.startswith("\x1b[?25l")
    assert text.endswith("\x1b[?25h\n")
    assert len(calls) == 3
