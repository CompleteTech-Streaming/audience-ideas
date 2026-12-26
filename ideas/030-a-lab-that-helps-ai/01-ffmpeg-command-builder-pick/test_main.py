"""Tests for the FFmpeg GPU command builder."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys

import main


def test_round_even_handles_odd_even_and_small_values() -> None:
    assert main.round_even(1920) == 1920
    assert main.round_even(1281) == 1280
    assert main.round_even(721) == 720
    assert main.round_even(3) == 2
    assert main.round_even(2) == 2
    assert main.round_even(1) == 2
    assert main.round_even(0) == 2
    assert main.round_even(-10) == 2


def test_round_even_offset_handles_odd_and_negative() -> None:
    assert main.round_even_offset(0) == 0
    assert main.round_even_offset(-5) == 0
    assert main.round_even_offset(421) == 420
    assert main.round_even_offset(420) == 420


def test_all_preset_combinations_produce_even_dimensions() -> None:
    for ci in range(len(main.CROPS)):
        for si in range(len(main.SIZES)):
            for ki in range(len(main.CODECS)):
                cmd_lines, explanations = main.build_command(ci, si, ki)
                joined = " ".join(main.ANSI_RE.sub("", line) for line in cmd_lines)
                assert "ffmpeg" in joined
                assert main.CODECS[ki].codec in joined
                assert len(explanations) == 8
                # Extract crop=W:H:X:Y,scale=W:H and verify all numbers are even.
                vf_part = joined.split('"', 2)[1]
                crop_part, scale_part = vf_part.split(",")
                crop_nums = [int(n) for n in crop_part.split("=")[1].split(":")]
                scale_nums = [int(n) for n in scale_part.split("=")[1].split(":")]
                assert all(n % 2 == 0 for n in crop_nums)
                assert all(n % 2 == 0 for n in scale_nums)
                assert crop_nums[0] >= 2 and crop_nums[1] >= 2
                assert scale_nums[0] >= 2 and scale_nums[1] >= 2


def test_render_frame_fits_within_60x18_for_all_states() -> None:
    for ci in range(len(main.CROPS)):
        for si in range(len(main.SIZES)):
            for ki in range(len(main.CODECS)):
                frame = main.render_frame(ci, si, ki, active_row=ki % 3, tick=ci)
                lines = frame.splitlines()
                assert len(lines) <= main.HEIGHT
                for line in lines:
                    assert main.visible_len(line) <= main.WIDTH


def test_cli_once_exits_quickly_and_prints_color_60x18() -> None:
    script = Path(__file__).with_name("main.py")
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    assert "\x1b[" in proc.stdout
    lines = proc.stdout.splitlines()
    assert len(lines) <= 18
    assert len(lines) == 18
    for line in lines:
        assert main.visible_len(line) <= 60
    assert "ffmpeg" in main.ANSI_RE.sub("", proc.stdout)
    assert "out.mp4" in main.ANSI_RE.sub("", proc.stdout)
