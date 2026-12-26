"""Tests for A sheep in a scarf counting snowflakes."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

from main import HEIGHT, WIDTH, CellBuffer, SheepScene, main, parse_args

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")
MAIN_PATH = Path(__file__).resolve().parent / "main.py"


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_cell_buffer_clips_out_of_bounds() -> None:
    """CellBuffer ignores writes outside WIDTH x HEIGHT."""
    buf = CellBuffer(width=5, height=3)
    buf.put(-1, 0, "X")
    buf.put(5, 0, "X")
    buf.put(0, -1, "X")
    buf.put(0, 3, "X")
    buf.put_text(3, 1, "HELLO")
    rendered = strip_ansi(buf.render()).splitlines()
    assert len(rendered) == 3
    assert all(len(line) == 5 for line in rendered)
    assert rendered[1] == "   HE"


def test_scene_dimensions_and_counting() -> None:
    """Rendered frames fit within 60x18 and count increases as snow falls."""
    scene = SheepScene(seed=123)
    initial_count = scene.counted
    for _ in range(40):
        scene.step()
    assert scene.counted > initial_count

    frame = scene.render_frame()
    assert "\x1b[" in frame
    plain_lines = strip_ansi(frame).splitlines()
    assert len(plain_lines) <= HEIGHT
    assert all(len(line) <= WIDTH for line in plain_lines)


def test_scene_reuses_snowflakes_without_leak() -> None:
    """Snowflake list stays bounded over many simulation steps."""
    scene = SheepScene(seed=99)
    initial_len = len(scene.flakes)
    for _ in range(200):
        scene.step()
    assert len(scene.flakes) == initial_len


def test_parse_args_once_flag() -> None:
    """parse_args recognizes --once and defaults to False."""
    assert parse_args([]).once is False
    assert parse_args(["--once"]).once is True


def test_main_once_in_process(capsys: object) -> None:
    """Calling main(['--once']) prints a coloured 60x18 picture and returns 0."""
    rc = main(["--once"])
    assert rc == 0
    captured = capsys.readouterr()  # type: ignore[attr-defined]
    assert "\x1b[" in captured.out
    lines = strip_ansi(captured.out).splitlines()
    assert 1 <= len(lines) <= HEIGHT
    assert all(len(line) <= WIDTH for line in lines)


def test_cli_once_subprocess() -> None:
    """Running main.py --once via subprocess finishes quickly with colour output."""
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0
    assert "\x1b[" in proc.stdout
    lines = strip_ansi(proc.stdout).splitlines()
    assert len(lines) <= HEIGHT
    assert all(len(line) <= WIDTH for line in lines)
    assert "Snowflakes:" in strip_ansi(proc.stdout)
