"""Tests for Page Packer."""

import subprocess
import sys
from pathlib import Path

import main

HERE = Path(__file__).resolve().parent


def test_wrap_text_respects_width_and_long_words():
    lines = main.wrap_text("hello world supercalifragilistic", width=10)
    assert all(len(line) <= 10 for line in lines)
    assert lines[0] == "hello"
    assert lines[1] == "world"
    assert "".join(lines[2:]) == "supercalifragilistic"


def test_wrap_text_empty_and_invalid_width():
    assert main.wrap_text("   \n\t  ", width=20) == []
    try:
        main.wrap_text("abc", width=0)
    except ValueError:
        pass
    else:
        raise AssertionError("Expected ValueError for non-positive width")


def test_pack_pages_four_quadrants_and_bounds():
    pages = main.pack_pages(main.SAMPLE_TEXT)
    assert len(pages) == 4
    assert [p.page_num for p in pages] == [1, 2, 3, 4]
    assert [p.quadrant for p in pages] == ["TL", "TR", "BL", "BR"]
    assert pages[0].bounds == (0, 0, 960, 540)
    assert pages[1].bounds == (960, 0, 1920, 540)
    assert pages[2].bounds == (0, 540, 960, 1080)
    assert pages[3].bounds == (960, 540, 1920, 1080)
    assert all(len(p.lines) <= main.DEFAULT_LINES_PER_PAGE for p in pages)
    assert not any(p.overflow for p in pages)


def test_pack_pages_marks_overflow_when_text_exceeds_four_pages():
    long_text = " ".join(["word"] * 200)
    pages = main.pack_pages(long_text)
    assert pages[-1].overflow is True


def test_find_word_case_insensitive_and_punctuation():
    pages = main.pack_pages(main.SAMPLE_TEXT)
    match = main.find_word(pages, "LANTERN")
    assert match is not None
    assert match.page_num in (1, 2, 3, 4)
    x0, y0, x1, y1 = match.bounds
    assert x0 <= match.pixel_x < x1
    assert y0 <= match.pixel_y < y1


def test_find_word_missing_or_blank():
    pages = main.pack_pages(main.SAMPLE_TEXT)
    assert main.find_word(pages, "nonexistentword") is None
    assert main.find_word(pages, "   ") is None


def test_once_output_fits_60x18_and_has_colour():
    output = main.run_once(query="lantern")
    assert "\x1b[" in output
    lines = output.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert main.visible_len(line) <= 60


def test_cli_once_runs_quickly_and_exits_zero():
    proc = subprocess.run(
        [sys.executable, str(HERE / "main.py"), "--once"],
        capture_output=True,
        text=True,
        timeout=5,
        check=True,
    )
    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    assert all(main.visible_len(line) <= 60 for line in lines)
    assert "PAGE PACKER 1920x1080" in main.ANSI_RE.sub("", proc.stdout)
    assert "lantern" in main.ANSI_RE.sub("", proc.stdout).lower()
