"""Tests for the GPU Video Capability Checker."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pytest

import main

HERE = Path(__file__).resolve().parent
MAIN_PY = HERE / "main.py"


def test_once_cli_outputs_60x18_colored_frame() -> None:
    proc = subprocess.run(
        [sys.executable, str(MAIN_PY), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    assert proc.returncode == 0
    assert "\033[" in proc.stdout

    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert main.visible_len(line) <= 60


def test_load_profiles_valid_and_invalid(tmp_path: Path) -> None:
    profiles = main.load_profiles()
    assert len(profiles) >= 1

    empty_file = tmp_path / "empty.json"
    empty_file.write_text('{"profiles": []}', encoding="utf-8")
    with pytest.raises(ValueError):
        main.load_profiles(empty_file)

    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{not json", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        main.load_profiles(bad_json)


def test_evaluate_format_reasons_for_each_failure_mode() -> None:
    fmt_4k_10b = main.VideoFormat("HEVC 10b 4K", "hevc", 10, 3840, 2160, 4)

    # 1. Missing codec block
    no_codec_gpu = {
        "name": "NoCodec",
        "vram_gb": 16,
        "max_width": 3840,
        "max_height": 2160,
        "max_bit_depth": 10,
        "codecs": {},
    }
    res = main.evaluate_format(no_codec_gpu, fmt_4k_10b)
    assert not res.decode_ok and not res.encode_ok
    assert "No HEVC hw block" in res.summary_reason

    # 2. Decode-only codec block
    dec_only_gpu = {
        **no_codec_gpu,
        "codecs": {"hevc": {"decode": True, "encode": False, "max_bit_depth": 10}},
    }
    res = main.evaluate_format(dec_only_gpu, fmt_4k_10b)
    assert res.decode_ok and not res.encode_ok
    assert "No HEVC encode block" in res.summary_reason

    # 3. Insufficient VRAM
    low_vram_gpu = {
        **no_codec_gpu,
        "vram_gb": 2,
        "codecs": {"hevc": {"decode": True, "encode": True, "max_bit_depth": 10}},
    }
    res = main.evaluate_format(low_vram_gpu, fmt_4k_10b)
    assert not res.decode_ok and not res.encode_ok
    assert "Need 4GB VRAM" in res.summary_reason

    # 4. Resolution too low
    low_res_gpu = {
        **no_codec_gpu,
        "max_width": 1920,
        "max_height": 1080,
        "codecs": {"hevc": {"decode": True, "encode": True, "max_bit_depth": 10}},
    }
    res = main.evaluate_format(low_res_gpu, fmt_4k_10b)
    assert not res.decode_ok and not res.encode_ok
    assert "Max 1080p (need 4K)" in res.summary_reason

    # 5. Bit depth too low
    low_bit_gpu = {
        **no_codec_gpu,
        "max_bit_depth": 8,
        "codecs": {"hevc": {"decode": True, "encode": True, "max_bit_depth": 8}},
    }
    res = main.evaluate_format(low_bit_gpu, fmt_4k_10b)
    assert not res.decode_ok and not res.encode_ok
    assert "Max 8-bit (need 10-bit)" in res.summary_reason

    # 6. Full pass
    ok_gpu = {
        **no_codec_gpu,
        "codecs": {"hevc": {"decode": True, "encode": True, "max_bit_depth": 10}},
    }
    res = main.evaluate_format(ok_gpu, fmt_4k_10b)
    assert res.decode_ok and res.encode_ok


def test_render_frame_clamps_to_60x18_even_with_long_fields() -> None:
    profile = {
        "name": "VeryLongMadeUpGpuProfileNameThatExceedsWidth",
        "vram_gb": 32,
        "max_width": 7680,
        "max_height": 4320,
        "max_bit_depth": 12,
        "codecs": {"h264": {"decode": True, "encode": True, "max_bit_depth": 10}},
        "tip": "A" * 120,
    }
    results = main.evaluate_profile(profile)
    for revealed in (0, 3, len(results)):
        frame = main.render_frame(profile, results, revealed_count=revealed)
        assert len(frame) == 18
        for row in frame:
            assert main.visible_len(row) == 60
