"""Unit tests for the Reader Router terminal program."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import main

HERE = Path(__file__).resolve().parent


def test_classify_prose() -> None:
    lines = [
        "Video frames often mix text styles.",
        "Before an AI reads words, it checks layout.",
        "Prose flows in natural sentences.",
    ]
    result, reader = main.route_page(lines)
    assert result.page_type == "prose"
    assert reader.reader_name == "FlowReader"
    assert sum(result.scores.values()) == 100


def test_classify_code() -> None:
    lines = [
        "def greet(name):",
        "    if name == 'AI':",
        "        return 'hello'",
    ]
    result, reader = main.route_page(lines)
    assert result.page_type == "code"
    assert reader.reader_name == "AstReader"


def test_classify_table() -> None:
    lines = [
        "| Key   | Value |",
        "|-------|-------|",
        "| prose | 97%   |",
        "| code  | 95%   |",
    ]
    result, reader = main.route_page(lines)
    assert result.page_type == "table"
    assert reader.reader_name == "GridReader"


def test_classify_hex() -> None:
    lines = [
        "0000: 48 65 6c 6c 6f 20 |Hello |",
        "0006: 57 6f 72 6c 64 21 |World!|",
    ]
    result, reader = main.route_page(lines)
    assert result.page_type == "hex"
    assert reader.reader_name == "ByteReader"


def test_empty_and_unknown_fallback() -> None:
    result = main.classify_page(["", "   "])
    assert result.page_type == "prose"
    assert result.confidence == 0
    assert main.choose_reader("unknown").reader_name == "FlowReader"


def test_render_frame_dimensions() -> None:
    for idx, page in enumerate(main.SAMPLE_PAGES):
        frame = main.render_frame(page, tick=12, page_index=idx)
        rows = frame.splitlines()
        assert len(rows) <= 18
        for row in rows:
            assert main.visible_len(row) <= 60


def test_cli_once_outputs_colored_60x18() -> None:
    proc = subprocess.run(
        [sys.executable, str(HERE / "main.py"), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=True,
    )
    assert "\x1b[" in proc.stdout
    rows = proc.stdout.splitlines()
    assert 1 <= len(rows) <= 18
    for row in rows:
        assert main.visible_len(row) <= 60
