"""Tests for the paper boat sailing through a rain of stars."""

from __future__ import annotations

import re
import time

import main as boat_main

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def test_once_dimensions_and_color(capsys) -> None:
    """--once prints a coloured 60x18 picture quickly and exits 0."""
    start = time.monotonic()
    rc = boat_main.main(["--once"])
    elapsed = time.monotonic() - start

    assert rc == 0
    assert elapsed < 2.0

    captured = capsys.readouterr().out
    assert "\x1b[" in captured

    plain_lines = strip_ansi(captured.rstrip("\n")).split("\n")
    assert len(plain_lines) <= 18
    assert len(plain_lines) == boat_main.HEIGHT
    for line in plain_lines:
        assert len(line) <= 60

    joined = "\n".join(plain_lines)
    assert "______" in joined  # Paper boat hull is visible.


def test_scene_stays_within_bounds_over_many_frames() -> None:
    """Stepping the scene many times never exceeds 60x18 or leaks ripples."""
    scene = boat_main.StarBoatScene(seed=123)
    for _ in range(120):
        scene.step()
        bx, by = scene._boat_position()
        assert 0 <= bx <= boat_main.WIDTH - 14
        assert 0 <= by <= boat_main.HEIGHT - 6

        frame = scene.render()
        plain_lines = strip_ansi(frame).split("\n")
        assert len(plain_lines) == boat_main.HEIGHT
        for line in plain_lines:
            assert len(line) <= boat_main.WIDTH

        for ripple in scene.ripples:
            assert 0 <= ripple.age < ripple.max_age
            assert 0 <= ripple.x < boat_main.WIDTH


def test_star_impact_creates_and_expires_ripples() -> None:
    """A star reaching the water surface creates a ripple that later expires."""
    scene = boat_main.StarBoatScene(seed=7)
    scene.stars = [
        boat_main.FallingStar(
            x=20.0,
            y=boat_main.WATER_TOP - 0.1,
            vx=-0.3,
            vy=0.5,
            length=3,
            head_char="★",
            head_color=boat_main.C_GOLD_BRIGHT,
            mid_color=boat_main.C_GOLD_SOFT,
            tail_color=boat_main.C_GOLD_DIM,
        )
    ]
    scene.ripples = []

    scene.step()
    assert len(scene.ripples) == 1
    assert scene.ripples[0].x == 20

    for _ in range(15):
        scene.step()
    assert all(r.age < r.max_age for r in scene.ripples)


def test_frames_mode_and_ctrl_c_cleanup(monkeypatch, capsys) -> None:
    """--frames exits cleanly and KeyboardInterrupt resets terminal state."""
    monkeypatch.setattr(boat_main.time, "sleep", lambda _s: None)
    assert boat_main.main(["--frames", "3"]) == 0
    out = capsys.readouterr().out
    assert boat_main.RESET in out

    def raise_interrupt(_seconds: float) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(boat_main.time, "sleep", raise_interrupt)
    rc = boat_main.run_animation(max_frames=0)
    assert rc == 0
    out = capsys.readouterr().out
    assert out.endswith(boat_main.RESET)
