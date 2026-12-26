import io
import re
import subprocess
import sys
from pathlib import Path

import main

MAIN = Path(__file__).resolve().parent / "main.py"
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def plain(lines):
    return [ANSI.sub("", line) for line in lines]


def test_frame_is_60_by_18():
    for f in (0, 1, 7, 100, 12345):
        grid = main.frame(f)
        assert len(grid) == main.HEIGHT
        assert all(len(row) == main.WIDTH for row in grid)


def test_every_line_fits_the_terminal():
    for f in range(0, 300, 7):
        lines = plain(main.to_text(main.frame(f)))
        assert len(lines) == main.HEIGHT
        assert all(len(line) == main.WIDTH for line in lines)


def test_flags_and_poles_are_drawn():
    for f in range(0, 60, 5):
        text = "".join(plain(main.to_text(main.frame(f))))
        assert text.count("\u25b6") >= main.FLAG_COUNT
        assert "\u2502" in text


def test_flags_wrap_around_without_errors():
    for f in range(0, 400, 37):
        main.to_text(main.frame(f))


def test_parade_moves_between_frames():
    a = plain(main.to_text(main.frame(0)))
    b = plain(main.to_text(main.frame(4)))
    assert a != b


def test_same_frame_gives_same_picture():
    assert main.frame(5) == main.frame(5)


def test_flags_use_several_colours():
    codes = set()
    for code in re.findall(r"\x1b\[(\d+)m", "".join(main.to_text(main.frame(main.ONCE_FRAME)))):
        codes.add(int(code))
    assert len(codes & set(main.FLAG_COLOURS)) >= 3


def test_no_colour_is_left_open_at_the_end_of_a_line():
    for line in main.to_text(main.frame(main.ONCE_FRAME)):
        open_colour = False
        for code in re.findall(r"\x1b\[(\d+)m", line):
            open_colour = code != "0"
        assert not open_colour


def test_plain_text_has_no_codes():
    lines = main.to_text(main.frame(3), colour=False)
    assert all("\x1b" not in line for line in lines)


def test_once_prints_one_picture(capsys):
    rc = main.main(["--once"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "\x1b[?25l" not in out
    lines = out.rstrip("\n").split("\n")
    assert len(lines) == main.HEIGHT
    assert all(len(line) <= main.WIDTH for line in plain(lines))
    assert "\x1b[" in out


def test_once_runs_as_a_program_quickly():
    result = subprocess.run(
        [sys.executable, str(MAIN), "--once"],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0
    assert len(result.stdout.rstrip("\n").split("\n")) == main.HEIGHT


def test_animation_writes_frames_and_restores_cursor():
    buf = io.StringIO()
    main.animate(buf, frames=3, sleep=lambda s: None)
    text = buf.getvalue()
    assert text.count(main.CURSOR_HOME) == 3
    assert text.startswith(main.HIDE_CURSOR)
    assert text.endswith(main.SHOW_CURSOR + main.RESET + "\n")


def test_ctrl_c_ends_cleanly_and_restores_cursor():
    buf = io.StringIO()

    def interrupt(seconds):
        raise KeyboardInterrupt

    rc = main.main([], out=buf, sleep=interrupt)
    assert rc == 0
    assert buf.getvalue().endswith(main.SHOW_CURSOR + main.RESET + "\n")
