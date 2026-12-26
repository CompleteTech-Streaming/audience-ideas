"""Tests for Seven swans swimming past in the moonlight."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from unittest import mock

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
SCRIPT_PATH = Path(__file__).resolve().parent / "main.py"


def _strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_render_frame_dimensions_and_color() -> None:
    """Every rendered frame fits within 60x18 and contains ANSI color codes."""
    for frame in (0, 1, 15, 60, 143):
        output = main.render_frame(frame)
        assert "\x1b[" in output
        lines = output.splitlines()
        assert len(lines) == main.HEIGHT
        for line in lines:
            visible = _strip_ansi(line)
            assert len(visible) <= main.WIDTH


def test_seven_swans_present() -> None:
    """All seven swans are defined and rendered in the initial frame."""
    assert len(main.SWAN_SPECS) == 7
    plain = _strip_ansi(main.render_frame(0))
    assert plain.count(">") == 7
    assert "Seven swans a-swimming in the moonlight" in plain


def test_once_cli_completes_quickly() -> None:
    """Running main.py --once prints a colored 60x18 picture and exits 0."""
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0
    assert "\x1b[" in proc.stdout
    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= main.HEIGHT
    for line in lines:
        assert len(_strip_ansi(line)) <= main.WIDTH


def test_sigint_clean_exit() -> None:
    """Interrupting the animation loop restores cursor and exits cleanly."""
    with mock.patch("main.time.sleep", side_effect=KeyboardInterrupt):
        with mock.patch("sys.stdout") as fake_stdout:
            rc = main.main([])
    assert rc == 0
    written = "".join(call.args[0] for call in fake_stdout.write.call_args_list)
    assert main.HIDE_CURSOR in written
    assert main.SHOW_CURSOR in written
    assert main.RESET in written
