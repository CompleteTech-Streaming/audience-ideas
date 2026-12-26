"""Tests for the thawing frozen fountain animation."""

from __future__ import annotations

from pathlib import Path
import re
import subprocess
import sys

import main

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
MAIN_PATH = Path(__file__).with_name("main.py")


def strip_ansi(text: str) -> str:
    return ANSI_RE.sub("", text)


def test_once_cli_output_bounds_and_color() -> None:
    proc = subprocess.run(
        [sys.executable, str(MAIN_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    assert "\x1b[38;5;" in proc.stdout
    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert len(strip_ansi(line)) <= 60


def test_canvas_bounds_and_empty_puts() -> None:
    canvas = main.Canvas()
    canvas.put(-1, 0, "X", 195)
    canvas.put(60, 0, "X", 195)
    canvas.put(0, -1, "X", 195)
    canvas.put(0, 18, "X", 195)
    canvas.put(5, 5, "", 195)
    canvas.text(58, 1, "ABCD", 195)

    plain = canvas.render_lines(use_color=False)
    assert len(plain) == main.HEIGHT
    assert all(len(row) == main.WIDTH for row in plain)
    assert plain[1][58:60] == "AB"


def test_thaw_clamping_and_status_transitions() -> None:
    cold = main.FountainSim(initial_thaw=-0.5)
    assert cold.thaw == 0.0
    assert cold.status_label()[0].strip() == "FROZEN"

    hot = main.FountainSim(initial_thaw=1.5)
    assert hot.thaw == 1.0
    assert hot.status_label()[0].strip() == "FLOWING"

    melting = main.FountainSim(initial_thaw=0.4)
    assert melting.status_label()[0].strip() == "MELTING"

    trickle = main.FountainSim(initial_thaw=0.65)
    assert trickle.status_label()[0].strip() == "TRICKLE"

    assert cold.temperature_c() < melting.temperature_c() < hot.temperature_c()


def test_simulation_cycle_and_drips_cleanup() -> None:
    sim = main.FountainSim(seed=42, initial_thaw=0.0)
    seen_modes = {sim.mode}
    for _ in range(500):
        sim.step()
        seen_modes.add(sim.mode)
        assert 0.0 <= sim.thaw <= 1.0
        canvas = main.Canvas()
        sim.draw(canvas)
        plain = canvas.render_lines(use_color=False)
        assert len(plain) == 18
        assert all(len(row) == 60 for row in plain)

    assert {"warming", "flowing", "cooling"}.issubset(seen_modes)
    # Advance to full flow where no new drips spawn; existing drips must clear
    sim_flow = main.FountainSim(seed=42, initial_thaw=0.5)
    for _ in range(15):
        sim_flow.step()
    sim_flow.thaw = 0.9
    for _ in range(30):
        sim_flow.step()
    assert sim_flow.drips == []
