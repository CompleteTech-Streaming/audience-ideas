import io
import re
import subprocess
import sys
import time
from pathlib import Path

import pytest

import main

HERE = Path(__file__).resolve().parent
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def visible(line: str) -> str:
    return ANSI.sub("", line)


def test_every_frame_fits_60_by_18():
    for tick in range(main.CYCLE * 2):
        lines = main.render(tick).lines()
        assert len(lines) == main.HEIGHT
        for line in lines:
            assert len(visible(line)) == main.WIDTH


def test_sprites_have_even_widths():
    assert {len(r) for r in main.MACHINE_ROWS} == {18}
    assert {len(r) for r in main.MUG_ROWS} == {7}
    assert {len(r) for r in main.BOARD_ROWS} == {14}
    for eyes, mouth in [("-_-", "..."), ("^_^", "\\_/")]:
        assert {len(r) for r in main.elf_rows(eyes, mouth)} == {9}


def test_fill_level_rises_then_empties():
    assert main.fill_level(0) == 0
    levels = [main.fill_level(t) for t in range(main.FULL_AT)]
    assert levels == sorted(levels)
    assert main.fill_level(main.FULL_AT) == 3
    assert main.fill_level(main.SERVE_END) == 0


def test_cups_served_counts_full_mugs():
    assert main.cups_served(0) == 0
    assert main.cups_served(main.FULL_AT) == 1
    assert main.cups_served(main.CYCLE) == 1
    assert main.cups_served(main.CYCLE + main.FULL_AT) == 2


def test_bar_is_clamped_and_fixed_width():
    assert main.bar(-1.0, 10) == "-" * 10
    assert main.bar(2.0, 10) == "#" * 10
    assert len(main.bar(0.5, 10)) == 10


def test_render_is_deterministic():
    assert main.render(17).lines() == main.render(17).lines()


def test_run_stops_after_max_frames(capsys):
    frames = []
    assert main.run(max_frames=3, sleep=lambda s: frames.append(s)) == 0
    assert len(frames) == 3
    out = capsys.readouterr().out
    assert out.count("COCOA-O-MATIC") == 3
    assert out.endswith(main.SHOW_CURSOR + "\n")


def test_ctrl_c_ends_cleanly(monkeypatch):
    calls = []

    def fake_sleep(_seconds):
        calls.append(1)
        if len(calls) == 2:
            raise KeyboardInterrupt

    buf = io.StringIO()
    monkeypatch.setattr(sys, "stdout", buf)
    assert main.run(sleep=fake_sleep) == 0
    out = buf.getvalue()
    assert out.endswith(main.RESET + main.SHOW_CURSOR + "\n")
    assert out.count("COCOA-O-MATIC") == 2


def test_main_once_prints_one_picture(capsys):
    assert main.main(["--once"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == main.HEIGHT
    assert all(len(visible(line)) <= main.WIDTH for line in lines)
    assert "\x1b[" in lines[0]
    assert "COCOA-O-MATIC" in visible("\n".join(lines))


def test_once_runs_as_a_script_and_ends_quickly():
    start = time.monotonic()
    result = subprocess.run(
        [sys.executable, str(HERE / "main.py"), "--once"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    elapsed = time.monotonic() - start
    assert result.returncode == 0
    assert result.stderr == ""
    assert elapsed < 2.0
    assert len(result.stdout.splitlines()) == main.HEIGHT


def test_bad_argument_is_rejected(capsys):
    with pytest.raises(SystemExit):
        main.main(["--nope"])
