"""Tests for Santa's Workshop QA Bench (jack-in-the-box quality checker)."""

from __future__ import annotations

import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import main as app

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT = Path(__file__).resolve().parent / "main.py"


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_canvas_clips_out_of_bounds() -> None:
    c = app.Canvas(width=10, height=5)
    c.put(-3, 0, "ABCDEF", fg="red")
    c.put(8, 4, "WXYZ", fg="green")
    c.put(0, -1, "TOP")
    c.put(0, 5, "BOTTOM")

    plain = c.render(color=False).splitlines()
    assert len(plain) == 5
    assert plain[0] == "DEF"
    assert plain[4].endswith("WX")
    assert all(len(line) <= 10 for line in plain)


def test_render_once_color_and_no_color() -> None:
    colored = app.render_once(color=True)
    plain = app.render_once(color=False)

    assert "\x1b[" in colored
    assert "\x1b[" not in plain
    assert strip_ansi(colored) == plain

    lines = plain.splitlines()
    assert 1 <= len(lines) <= 18
    assert all(len(line) <= 60 for line in lines)
    assert "BOING!" in plain
    assert "PASSED!" in plain
    assert "QA CHECKLIST" in plain


def test_all_animation_frames_fit_60x18_and_single_width() -> None:
    for variant in range(3):
        for tick in range(16):
            frame = app.build_frame(tick=tick, toy_variant=variant, box_num=42 + variant)
            colored = frame.render(color=True)
            plain = strip_ansi(colored)
            lines = plain.splitlines()
            assert len(lines) <= 18, f"tick={tick}, variant={variant} exceeded 18 rows"
            for row_idx, line in enumerate(lines):
                assert len(line) <= 60, (
                    f"tick={tick}, variant={variant}, row={row_idx} exceeded 60 cols"
                )
                for ch in line:
                    assert unicodedata.east_asian_width(ch) not in ("W", "F"), (
                        f"Wide char {ch!r} could break 60-col alignment"
                    )


def test_cli_once_runs_quickly_with_color() -> None:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    assert "\x1b[" in proc.stdout
    lines = strip_ansi(proc.stdout).splitlines()
    assert 1 <= len(lines) <= 18
    assert all(len(line) <= 60 for line in lines)


def test_run_animation_exits_cleanly_on_keyboard_interrupt(monkeypatch, capsys) -> None:
    def raise_interrupt(_seconds: float) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(app.time, "sleep", raise_interrupt)
    rc = app.run_animation(fps=10.0)
    assert rc == 0
    captured = capsys.readouterr()
    assert app.HIDE_CURSOR in captured.out
    assert app.SHOW_CURSOR in captured.out
    assert app.RESET in captured.out
