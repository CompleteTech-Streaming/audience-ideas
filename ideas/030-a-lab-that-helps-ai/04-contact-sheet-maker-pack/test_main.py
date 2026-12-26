"""Tests for the 2x2 Contact Sheet Maker."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

import main as csm

SCRIPT_PATH = Path(__file__).with_name("main.py")


def test_pack_exact_and_partial_sheets() -> None:
    moments = [csm.Moment(i * 1000, f"Frame {i}") for i in range(6)]
    sheets = csm.pack_contact_sheets(moments)
    assert len(sheets) == 2
    assert [m.timestamp_ms for m in sheets[0].slots if m is not None] == [0, 1000, 2000, 3000]
    assert sheets[1].slots[0] == moments[4]
    assert sheets[1].slots[1] == moments[5]
    assert sheets[1].slots[2] is None
    assert sheets[1].slots[3] is None


def test_round_trip_all_demo_sheets_and_quadrants() -> None:
    sheets = csm.pack_contact_sheets(csm.demo_moments())
    assert len(sheets) == 3
    for s_idx, sheet in enumerate(sheets):
        for q_idx in range(csm.QUADRANT_COUNT):
            ts, (found_s, found_q) = csm.verify_round_trip(sheets, s_idx, q_idx)
            assert (found_s, found_q) == (s_idx, q_idx)
            assert ts == sheet.slots[q_idx].timestamp_ms  # type: ignore[union-attr]


@pytest.mark.parametrize(
    ("spec", "expected"),
    [
        (0, 0),
        ("0", 0),
        ("TL", 0),
        ("q1", 0),
        ((0, 0), 0),
        (1, 1),
        ("TR", 1),
        ("Q2", 1),
        ((0, 1), 1),
        (2, 2),
        ("BL", 2),
        ("Q3", 2),
        ((1, 0), 2),
        (3, 3),
        ("br", 3),
        ("Q4", 3),
        ((1, 1), 3),
    ],
)
def test_quadrant_formats_round_trip(spec: int | str | tuple[int, int], expected: int) -> None:
    sheets = csm.pack_contact_sheets(csm.demo_moments())
    ts, (found_s, found_q) = csm.verify_round_trip(sheets, 1, spec)
    assert found_s == 1
    assert found_q == expected
    assert ts == csm.quadrant_to_timestamp(sheets[1], expected)


def test_validation_and_error_cases() -> None:
    with pytest.raises(ValueError, match="empty"):
        csm.pack_contact_sheets([])

    with pytest.raises(ValueError, match="non-negative"):
        csm.Moment(-100, "Negative")

    with pytest.raises(ValueError, match="empty"):
        csm.Moment(100, "   ")

    with pytest.raises(ValueError, match="Duplicate"):
        csm.pack_contact_sheets([csm.Moment(500, "A"), csm.Moment(500, "B")])

    with pytest.raises(ValueError, match="non-decreasing"):
        csm.pack_contact_sheets([csm.Moment(1000, "A"), csm.Moment(500, "B")])

    for bad_q in (-1, 4, "XX", "Q5", (2, 0), True):
        with pytest.raises(ValueError):
            csm.parse_quadrant(bad_q)  # type: ignore[arg-type]

    partial = csm.pack_contact_sheets([csm.Moment(1000, "Only One")])
    with pytest.raises(ValueError, match="empty"):
        csm.quadrant_to_timestamp(partial[0], "BR")

    with pytest.raises(KeyError):
        csm.timestamp_to_location(partial, 9999)

    with pytest.raises(IndexError):
        csm.verify_round_trip(partial, 5, 0)


def test_format_timestamp() -> None:
    assert csm.format_timestamp(0) == "00:00.0"
    assert csm.format_timestamp(1500) == "00:01.5"
    assert csm.format_timestamp(65400) == "01:05.4"
    with pytest.raises(ValueError):
        csm.format_timestamp(-1)


def test_render_frame_fits_60x18() -> None:
    sheets = csm.pack_contact_sheets(csm.demo_moments())
    for s_idx in range(len(sheets)):
        for q_idx in range(csm.QUADRANT_COUNT):
            for revealed in (1, 4):
                frame = csm.render_frame(
                    sheets,
                    sheet_index=s_idx,
                    active_quadrant=q_idx,
                    revealed_count=revealed,
                )
                lines = frame.splitlines()
                assert len(lines) <= csm.MAX_ROWS
                for line in lines:
                    assert csm.visible_len(line) <= csm.MAX_COLS


def test_cli_once_outputs_color_and_fits_60x18() -> None:
    result = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    assert "\x1b[" in result.stdout
    lines = result.stdout.splitlines()
    assert 1 <= len(lines) <= csm.MAX_ROWS
    for line in lines:
        assert csm.visible_len(line) <= csm.MAX_COLS
