"""Tests for Santa's Workshop letter sorter and stamping machine."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys

import main as sorter

FOLDER = Path(__file__).resolve().parent
MAIN_PATH = FOLDER / "main.py"


def test_once_cli_output_fits_60x18_and_has_color() -> None:
    """Running main.py --once prints a coloured <=60x18 frame and exits 0."""
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "\x1b[" in proc.stdout, "Expected ANSI colour sequences in --once output"

    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18, f"Expected <=18 lines, got {len(lines)}"
    for idx, line in enumerate(lines):
        plain = sorter.strip_ansi(line)
        assert len(plain) <= 60, f"Line {idx} exceeds 60 cols ({len(plain)}): {plain!r}"


def test_build_once_state_is_mid_stamp() -> None:
    """The --once snapshot shows an active stamp and populated bins."""
    state = sorter.build_once_state()
    frame = sorter.render_frame(state)
    plain = sorter.strip_ansi(frame)

    assert state.piston_depth == 2
    assert any(lt.stamped for lt in state.letters)
    assert "INBOX" in plain
    assert "STAMPING PRESS" in plain
    assert "TOYS" in plain
    assert "NICE" in plain
    assert "COAL" in plain
    assert "NP!" in plain


def test_workshop_state_stamps_and_sorts_letters() -> None:
    """Letters spawn, get stamped at STAMP_X, and increment destination bin counts."""
    state = sorter.WorkshopState()
    initial_total = sum(state.counts)

    # Run enough steps for at least two letters to be stamped and sorted
    saw_stamped = False
    for _ in range(90):
        state.step()
        if any(lt.stamped for lt in state.letters):
            saw_stamped = True

    assert saw_stamped
    assert sum(state.counts) > initial_total


def test_canvas_clips_out_of_bounds_writes() -> None:
    """Canvas safely ignores writes outside its 60x17 bounds."""
    canvas = sorter.Canvas(10, 5)
    canvas.put(-1, 0, "X")
    canvas.put(10, 0, "X")
    canvas.put(0, -1, "X")
    canvas.put(0, 5, "X")
    canvas.text(8, 2, "HELLO", sorter.BRIGHT_RED)

    rendered_lines = sorter.strip_ansi(canvas.render()).splitlines()
    assert len(rendered_lines) == 5
    assert all(len(line) == 10 for line in rendered_lines)
    assert rendered_lines[2].endswith("HE")


def test_main_once_returns_zero(capsys: object) -> None:
    """Calling main(['--once']) directly returns exit code 0."""
    rc = sorter.main(["--once"])
    assert rc == 0
