"""Contact sheet maker: pack 4 video moments into a 2x2 sheet and round-trip timestamps."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import re
import sys
import time
from typing import Sequence

MAX_COLS = 60
MAX_ROWS = 18
QUADRANT_COUNT = 4

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"
CYAN = "\x1b[36m"
BRIGHT_CYAN = "\x1b[96m"
YELLOW = "\x1b[33m"
BRIGHT_YELLOW = "\x1b[93m"
GREEN = "\x1b[32m"
BRIGHT_GREEN = "\x1b[92m"
MAGENTA = "\x1b[35m"
BLUE = "\x1b[34m"
BRIGHT_BLUE = "\x1b[94m"
RED = "\x1b[31m"
BRIGHT_RED = "\x1b[91m"
WHITE = "\x1b[97m"
GRAY = "\x1b[90m"

QUADRANT_NAMES = ("TL", "TR", "BL", "BR")
QUADRANT_COORDS = ((0, 0), (0, 1), (1, 0), (1, 1))
_NAME_TO_INDEX = {name: idx for idx, name in enumerate(QUADRANT_NAMES)}
_COORD_TO_INDEX = {coord: idx for idx, coord in enumerate(QUADRANT_COORDS)}


@dataclass(frozen=True)
class Moment:
    """A single sampled video moment."""

    timestamp_ms: int
    title: str
    art_key: str = "pulse"

    def __post_init__(self) -> None:
        if self.timestamp_ms < 0:
            raise ValueError(f"timestamp_ms must be non-negative, got {self.timestamp_ms}")
        if not self.title.strip():
            raise ValueError("title must not be empty")


@dataclass(frozen=True)
class ContactSheet:
    """A 2x2 grid holding up to 4 video moments."""

    sheet_index: int
    slots: tuple[Moment | None, Moment | None, Moment | None, Moment | None]

    def __post_init__(self) -> None:
        if self.sheet_index < 0:
            raise ValueError(f"sheet_index must be non-negative, got {self.sheet_index}")
        if len(self.slots) != QUADRANT_COUNT:
            raise ValueError(f"ContactSheet must have {QUADRANT_COUNT} slots")

    def get(self, quadrant: int | str | tuple[int, int]) -> Moment | None:
        """Return the Moment in the given quadrant, or None if empty."""
        idx = parse_quadrant(quadrant)
        return self.slots[idx]


def visible_len(text: str) -> int:
    """Return the printable character width of a string excluding ANSI escapes."""
    return len(ANSI_RE.sub("", text))


def format_timestamp(timestamp_ms: int) -> str:
    """Format milliseconds as MM:SS.d (e.g. 00:12.5)."""
    if timestamp_ms < 0:
        raise ValueError(f"timestamp_ms must be non-negative, got {timestamp_ms}")
    total_tenths = timestamp_ms // 100
    tenths = total_tenths % 10
    total_seconds = total_tenths // 10
    seconds = total_seconds % 60
    minutes = total_seconds // 60
    return f"{minutes:02d}:{seconds:02d}.{tenths}"


def parse_quadrant(quadrant: int | str | tuple[int, int]) -> int:
    """Normalize a quadrant (0..3, 'TL'/'TR'/'BL'/'BR', 'Q1'..'Q4', or (row, col)) to 0..3."""
    if isinstance(quadrant, bool):
        raise ValueError(f"Invalid quadrant: {quadrant!r}")
    if isinstance(quadrant, int):
        if 0 <= quadrant < QUADRANT_COUNT:
            return quadrant
        raise ValueError(f"Quadrant index out of range (0..3): {quadrant}")
    if isinstance(quadrant, str):
        key = quadrant.strip().upper()
        if key in _NAME_TO_INDEX:
            return _NAME_TO_INDEX[key]
        if key.isdigit():
            idx = int(key)
            if 0 <= idx < QUADRANT_COUNT:
                return idx
        if key.startswith("Q") and key[1:].isdigit():
            q_num = int(key[1:])
            if 1 <= q_num <= QUADRANT_COUNT:
                return q_num - 1
        raise ValueError(f"Unknown quadrant label: {quadrant!r}")
    if isinstance(quadrant, tuple) and len(quadrant) == 2:
        if quadrant in _COORD_TO_INDEX:
            return _COORD_TO_INDEX[quadrant]
        raise ValueError(f"Quadrant (row, col) out of range: {quadrant!r}")
    raise ValueError(f"Invalid quadrant specification: {quadrant!r}")


def pack_contact_sheets(moments: Sequence[Moment]) -> list[ContactSheet]:
    """Pack a sequence of video moments into 2x2 ContactSheet pages."""
    if not moments:
        raise ValueError("Cannot pack an empty sequence of moments")

    seen_timestamps: set[int] = set()
    prev_ts = -1
    for moment in moments:
        if moment.timestamp_ms in seen_timestamps:
            raise ValueError(f"Duplicate timestamp_ms: {moment.timestamp_ms}")
        if moment.timestamp_ms < prev_ts:
            raise ValueError("Moments must be ordered by non-decreasing timestamp_ms")
        seen_timestamps.add(moment.timestamp_ms)
        prev_ts = moment.timestamp_ms

    sheets: list[ContactSheet] = []
    for sheet_idx, offset in enumerate(range(0, len(moments), QUADRANT_COUNT)):
        chunk = list(moments[offset : offset + QUADRANT_COUNT])
        while len(chunk) < QUADRANT_COUNT:
            chunk.append(None)
        sheets.append(ContactSheet(sheet_index=sheet_idx, slots=tuple(chunk)))  # type: ignore[arg-type]
    return sheets


def quadrant_to_timestamp(
    sheet: ContactSheet, quadrant: int | str | tuple[int, int]
) -> int:
    """Turn a ContactSheet and quadrant back into its exact timestamp_ms."""
    idx = parse_quadrant(quadrant)
    moment = sheet.slots[idx]
    if moment is None:
        raise ValueError(f"Sheet {sheet.sheet_index} quadrant {idx} ({QUADRANT_NAMES[idx]}) is empty")
    return moment.timestamp_ms


def timestamp_to_location(
    sheets: Sequence[ContactSheet], timestamp_ms: int
) -> tuple[int, int]:
    """Find (sheet_index, quadrant_index) for a given timestamp_ms."""
    if timestamp_ms < 0:
        raise ValueError(f"timestamp_ms must be non-negative, got {timestamp_ms}")
    for sheet in sheets:
        for q_idx, moment in enumerate(sheet.slots):
            if moment is not None and moment.timestamp_ms == timestamp_ms:
                return (sheet.sheet_index, q_idx)
    raise KeyError(f"Timestamp {timestamp_ms} ms not found in any contact sheet")


def verify_round_trip(
    sheets: Sequence[ContactSheet],
    sheet_index: int,
    quadrant: int | str | tuple[int, int],
) -> tuple[int, tuple[int, int]]:
    """Round-trip (sheet_index, quadrant) -> timestamp_ms -> (sheet_index, quadrant)."""
    if not (0 <= sheet_index < len(sheets)):
        raise IndexError(f"sheet_index out of range: {sheet_index}")
    q_idx = parse_quadrant(quadrant)
    ts = quadrant_to_timestamp(sheets[sheet_index], q_idx)
    found_sheet, found_q = timestamp_to_location(sheets, ts)
    if (found_sheet, found_q) != (sheet_index, q_idx):
        raise AssertionError(
            f"Round-trip mismatch: ({sheet_index}, {q_idx}) -> {ts} -> ({found_sheet}, {found_q})"
        )
    return ts, (found_sheet, found_q)


def demo_moments() -> list[Moment]:
    """Return 12 festive, family-friendly video moments (3 full 2x2 sheets)."""
    return [
        Moment(1500, "Snowfall", "snow"),
        Moment(4000, "Star Train", "train"),
        Moment(6500, "Campfire", "fire"),
        Moment(9000, "Lighthouse", "lighthouse"),
        Moment(12000, "Comet Arc", "comet"),
        Moment(14500, "Bot Wave", "robot"),
        Moment(17000, "Pine Hills", "hills"),
        Moment(19500, "Moonrise", "moon"),
        Moment(22000, "Aurora", "aurora"),
        Moment(24500, "Sailboat", "boat"),
        Moment(27000, "Lanterns", "lantern"),
        Moment(29500, "Clockwork", "gear"),
    ]


def _frame_art(art_key: str, tick: int) -> list[str]:
    """Return 4 rows of 24-visible-char ANSI art for a quadrant thumbnail."""
    spark = "*" if tick % 2 == 0 else "+"
    wave = "~" if tick % 2 == 0 else "-"
    blink = "o" if tick % 2 == 0 else "O"

    art_map: dict[str, list[str]] = {
        "snow": [
            f"  {WHITE}{spark}   {CYAN}.   {WHITE}*     {CYAN}.   {WHITE}{spark}   ",
            f"    {CYAN}.   {WHITE}*     {CYAN}.   {WHITE}*     ",
            f"  {BRIGHT_CYAN}▄██▄   {GREEN}▲▲   {BRIGHT_CYAN}▄██▄      ",
            f"{BRIGHT_CYAN}████████████████████████",
        ],
        "train": [
            f"      {GRAY}o O o             ",
            f"  {BRIGHT_YELLOW}★  {RED}▄█▄▄  {BLUE}▄▄▄  {BLUE}▄▄▄     ",
            f"    {RED}██████ {BLUE}███  {BLUE}███     ",
            f"{GRAY}═══{YELLOW}o══o══o═o═o══o═o═════",
        ],
        "fire": [
            f"      {WHITE}{spark}       {YELLOW}{spark}         ",
            f"        {BRIGHT_YELLOW}▲▲▲             ",
            f"       {BRIGHT_RED}█████   {GREEN}▲▲       ",
            f"  {YELLOW}▄▄▄▄{RED}▓▓▓▓▓{YELLOW}▄▄▄▄▄▄▄▄▄▄▄  ",
        ],
        "lighthouse": [
            f"   {BRIGHT_YELLOW}╲╲╲ {WHITE}{blink} {BRIGHT_YELLOW}╱╱╱    {WHITE}{spark}       ",
            f"      {RED}███               ",
            f"      {WHITE}███      {BRIGHT_CYAN}▲        ",
            f"{BLUE}≈{wave}≈{wave}≈{GRAY}█████{BLUE}≈{wave}≈{wave}≈{wave}≈{wave}≈{wave}≈{wave}≈{wave}",
        ],
        "comet": [
            f"  {WHITE}{spark}        {BRIGHT_YELLOW}───══{WHITE}★        ",
            f"      {CYAN}.      {YELLOW}╲          ",
            f"             {BRIGHT_CYAN}▲▲   {WHITE}{spark}     ",
            f"  {BLUE}▄▄▄▄▄▄▄▄▄{BRIGHT_BLUE}████{BLUE}▄▄▄▄▄▄▄  ",
        ],
        "robot": [
            f"         {BRIGHT_CYAN}┌───┐          ",
            f"       {YELLOW}{spark}─┤{BRIGHT_GREEN}{blink} {blink}{BRIGHT_CYAN}├─         ",
            f"         └───┘          ",
            f"        {CYAN}▄█████▄         ",
        ],
        "hills": [
            f"    {BRIGHT_YELLOW}☀     {WHITE}{spark}      {CYAN}.      ",
            f"       {GREEN}▄▲▄      {BRIGHT_GREEN}▄▲▄     ",
            f"     {GREEN}▄█████▄  {BRIGHT_GREEN}▄█████▄   ",
            f"{GREEN}████████████████████████",
        ],
        "moon": [
            f"  {WHITE}{spark}      {BRIGHT_YELLOW}◐   {WHITE}.     {spark}    ",
            f"     {WHITE}.        {CYAN}.         ",
            f"   {BLUE}▄██▄   {BRIGHT_BLUE}▄███▄         ",
            f"{BLUE}≈{wave}≈{wave}≈{wave}≈{wave}≈{wave}≈{wave}≈{wave}≈{wave}≈{wave}≈{wave}≈{wave}≈{wave}",
        ],
        "aurora": [
            f"  {BRIGHT_GREEN}∿∿∿{BRIGHT_CYAN}∿∿∿{MAGENTA}∿∿∿{BRIGHT_GREEN}∿∿∿          ",
            f"    {GREEN}∿∿∿{CYAN}∿∿∿{MAGENTA}∿∿∿           ",
            f"  {GRAY}▲   ▲▲   ▲   ▲▲       ",
            f"{BLUE}▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄▄",
        ],
        "boat": [
            f"         {WHITE}▲      {BRIGHT_YELLOW}☀       ",
            f"        {WHITE}███             ",
            f"      {RED}▀█████▀           ",
            f"{BRIGHT_BLUE}≈{wave}≈{wave}≈{wave}≈{wave}≈{wave}≈{wave}≈{wave}≈{wave}≈{wave}≈{wave}≈{wave}≈{wave}",
        ],
        "lantern": [
            f"   {BRIGHT_YELLOW}▄█▄    {YELLOW}▄█▄    {BRIGHT_YELLOW}▄█▄    ",
            f"   {BRIGHT_RED}█{BRIGHT_YELLOW}{blink}{BRIGHT_RED}█    {RED}█{YELLOW}{blink}{RED}█    {BRIGHT_RED}█{BRIGHT_YELLOW}{blink}{BRIGHT_RED}█    ",
            f"    {YELLOW}▀      {RED}▀      {YELLOW}▀     ",
            f"  {GRAY}────────────────────  ",
        ],
        "gear": [
            f"      {BRIGHT_CYAN}▄█▄     {YELLOW}▄█▄       ",
            f"     {BRIGHT_CYAN}█ {WHITE}{blink} {BRIGHT_CYAN}█   {YELLOW}█ {WHITE}+ {YELLOW}█      ",
            f"      {BRIGHT_CYAN}▀█▀     {YELLOW}▀█▀       ",
            f"  {GRAY}════════════════════  ",
        ],
    }
    rows = art_map.get(art_key, art_map["snow"])
    padded: list[str] = []
    for r in rows:
        vis = visible_len(r)
        if vis < 24:
            r = r + (" " * (24 - vis))
        padded.append(r + RESET)
    return padded


def _render_quadrant(
    sheet: ContactSheet,
    q_idx: int,
    active: bool,
    revealed: bool,
    tick: int,
) -> list[str]:
    """Render one 28x6 quadrant box."""
    moment = sheet.slots[q_idx]
    q_label = f"Q{q_idx + 1} {QUADRANT_NAMES[q_idx]}"
    border_col = BRIGHT_YELLOW if active else (CYAN if revealed else GRAY)

    if moment is None or not revealed:
        top_text = f"─ {q_label} ──────── --:--.- ─"
        bot_text = "─ [empty slot] ───────────"
        art_rows = [
            f"  {GRAY}░░░░░░░░░░░░░░░░░░░░  {RESET}",
            f"  {GRAY}░░ awaiting frame ░░  {RESET}",
            f"  {GRAY}░░    [{q_label}]     ░░  {RESET}",
            f"  {GRAY}░░░░░░░░░░░░░░░░░░░░  {RESET}",
        ]
    else:
        ts_str = format_timestamp(moment.timestamp_ms)
        marker = "▶" if active else "─"
        top_text = f"{marker} {q_label} ──────── {ts_str} ─"
        title = moment.title[:14]
        dashes = "─" * max(1, 21 - len(title))
        bot_text = f"─ [{title}] {dashes}"
        art_rows = _frame_art(moment.art_key, tick)

    top_line = f"{border_col}┌{top_text}┐{RESET}"
    bot_line = f"{border_col}└{bot_text}┘{RESET}"

    lines = [top_line]
    for row in art_rows:
        lines.append(f"{border_col}│{RESET} {row} {border_col}│{RESET}")
    lines.append(bot_line)
    return lines


def _pad_line(text: str, width: int = MAX_COLS) -> str:
    """Pad a line with spaces on the right to exact visible width (no overflow)."""
    vis = visible_len(text)
    if vis > width:
        raise ValueError(f"Line exceeds {width} visible chars ({vis}): {ANSI_RE.sub('', text)!r}")
    return text + (" " * (width - vis))


def render_frame(
    sheets: Sequence[ContactSheet],
    sheet_index: int,
    active_quadrant: int,
    revealed_count: int = 4,
    tick: int = 0,
    status_note: str = "Ctrl+C to exit",
) -> str:
    """Render a complete <= 60x18 ANSI frame for the contact sheet maker."""
    sheet = sheets[sheet_index]
    ts, (rt_sheet, rt_q) = verify_round_trip(sheets, sheet_index, active_quadrant)
    ts_str = format_timestamp(ts)
    q_name = QUADRANT_NAMES[active_quadrant]
    r_coord, c_coord = QUADRANT_COORDS[active_quadrant]

    # Row 1: Header (60 chars)
    header_left = f"{BOLD}{BRIGHT_CYAN}◈ VIDEO LAB: CONTACT SHEET{RESET}"
    header_right = f"{YELLOW}SHEET {sheet_index + 1:02d}/{len(sheets):02d}{RESET} {BRIGHT_GREEN}{ts_str}{RESET}"
    gap = MAX_COLS - visible_len(header_left) - visible_len(header_right)
    row1 = header_left + (" " * max(1, gap)) + header_right

    # Row 2: Timeline bar showing all 12 moments, highlighting the 4 in this sheet
    dots: list[str] = []
    for s_idx, s in enumerate(sheets):
        for q_i, m in enumerate(s.slots):
            if m is None:
                continue
            if s_idx == sheet_index and q_i == active_quadrant:
                dots.append(f"{BRIGHT_YELLOW}◆{RESET}")
            elif s_idx == sheet_index:
                dots.append(f"{BRIGHT_CYAN}●{RESET}")
            else:
                dots.append(f"{GRAY}·{RESET}")
    timeline_bar = f"{GRAY}Timeline:{RESET} " + "─".join(dots) + f" {DIM}[4 moments -> 2x2]{RESET}"
    row2 = _pad_line(timeline_bar)

    # Rows 3-14: 2x2 grid (two 28-wide boxes + 2-space gap = 58 chars, centered with 1 space)
    q_boxes = [
        _render_quadrant(
            sheet,
            q_i,
            active=(q_i == active_quadrant),
            revealed=(q_i < revealed_count),
            tick=tick,
        )
        for q_i in range(QUADRANT_COUNT)
    ]

    grid_rows: list[str] = []
    for row_idx in range(6):
        grid_rows.append(_pad_line(f" {q_boxes[0][row_idx]}  {q_boxes[1][row_idx]}"))
    for row_idx in range(6):
        grid_rows.append(_pad_line(f" {q_boxes[2][row_idx]}  {q_boxes[3][row_idx]}"))

    # Row 15: Forward decode (Sheet + Quadrant -> Timestamp)
    decode_line = (
        f"{CYAN}Decode:{RESET} Sheet #{sheet_index + 1} + "
        f"{BRIGHT_YELLOW}Q{active_quadrant + 1}({q_name}){RESET} "
        f"{GRAY}──▶{RESET} {BRIGHT_GREEN}{ts_str}{RESET} "
        f"{DIM}({ts} ms){RESET}"
    )
    row15 = _pad_line(decode_line)

    # Row 16: Reverse lookup + round-trip check
    lookup_line = (
        f"{CYAN}Lookup:{RESET} {BRIGHT_GREEN}{ts_str}{RESET} "
        f"{GRAY}──▶{RESET} Sheet #{rt_sheet + 1} R{r_coord}C{c_coord} "
        f"(Q{rt_q + 1}) {BRIGHT_GREEN}[ROUND-TRIP ✓]{RESET}"
    )
    row16 = _pad_line(lookup_line)

    # Row 17: Sprocket footer
    row17 = _pad_line(f"{GRAY}◧ 2x2 Contact Sheet Maker{RESET} {DIM}│{RESET} {WHITE}{status_note}{RESET}")
    # Row 18: Filmstrip sprocket edge
    row18 = f"{GRAY}" + ("▀▄" * (MAX_COLS // 2)) + RESET

    all_rows = [row1, row2, *grid_rows, row15, row16, row17, row18]
    if len(all_rows) > MAX_ROWS:
        raise ValueError(f"Frame has {len(all_rows)} rows, max is {MAX_ROWS}")
    return "\n".join(all_rows)


def run_once(sheet_index: int = 0, quadrant: int = 2) -> None:
    """Print one finished 60x18 picture in colour and exit."""
    sheets = pack_contact_sheets(demo_moments())
    s_idx = sheet_index % len(sheets)
    q_idx = parse_quadrant(quadrant)
    frame = render_frame(
        sheets,
        sheet_index=s_idx,
        active_quadrant=q_idx,
        revealed_count=4,
        tick=0,
        status_note="Round-trip verified ✓",
    )
    print(frame)


def run_animation(interval_s: float = 0.45) -> None:
    """Run the 60x18 terminal animation until Ctrl+C."""
    sheets = pack_contact_sheets(demo_moments())
    sys.stdout.write("\x1b[?25l\x1b[2J\x1b[H")
    sys.stdout.flush()
    tick = 0
    try:
        while True:
            sheet_idx = (tick // 8) % len(sheets)
            phase = tick % 8
            if phase < 4:
                revealed = phase + 1
                active_q = phase
                note = f"Packing Q{active_q + 1}... (Ctrl+C to exit)"
            else:
                revealed = 4
                active_q = phase - 4
                note = "Verifying round-trip (Ctrl+C to exit)"

            frame = render_frame(
                sheets,
                sheet_index=sheet_idx,
                active_quadrant=active_q,
                revealed_count=revealed,
                tick=tick,
                status_note=note,
            )
            sys.stdout.write("\x1b[H" + frame)
            sys.stdout.flush()
            tick += 1
            time.sleep(interval_s)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(f"{RESET}\x1b[?25h\nContact sheet maker closed.\n")
        sys.stdout.flush()


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Pack 4 video moments into a 2x2 contact sheet and round-trip timestamps."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished 60x18 picture in colour and exit.",
    )
    parser.add_argument(
        "--sheet",
        type=int,
        default=0,
        help="Zero-based sheet index to display with --once (default: 0).",
    )
    parser.add_argument(
        "--quadrant",
        default="2",
        help="Active quadrant (0..3, TL/TR/BL/BR, or Q1..Q4) for --once (default: 2).",
    )
    args = parser.parse_args(argv)

    if args.once:
        run_once(sheet_index=args.sheet, quadrant=parse_quadrant(args.quadrant))
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
