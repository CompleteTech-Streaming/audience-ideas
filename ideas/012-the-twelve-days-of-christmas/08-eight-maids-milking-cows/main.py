#!/usr/bin/env python3
"""Eight maids milking cows in rhythm - Day 8 of The Twelve Days of Christmas."""

from __future__ import annotations

import argparse
import re
import sys
import time

WIDTH = 60
HEIGHT = 18
MAID_COUNT = 8

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

# Standard 16-color ANSI foreground codes
RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
MAGENTA = "\033[95m"
CYAN = "\033[96m"
WHITE = "\033[97m"
GRAY = "\033[90m"
BROWN = "\033[33m"
SILVER = "\033[37m"

HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_SCREEN = "\033[2J"
HOME_CURSOR = "\033[H"

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")

DRESS_COLORS = [RED, GREEN, BLUE, MAGENTA, CYAN, YELLOW, RED, GREEN]
COW_COLORS = [WHITE, BROWN, WHITE, GRAY, BROWN, WHITE, GRAY, WHITE]
FILL_CHARS = [" ", "▁", "▂", "▃", "▄", "▅", "▆", "▇", "█"]
BEAT_LABELS = ["1", "&", "2", "&", "3", "&", "4", "&"]


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences to measure visible character width."""
    return ANSI_RE.sub("", text)


def pad_visible(text: str, target_width: int) -> str:
    """Pad or truncate ANSI-colored text to an exact visible width."""
    visible_len = len(strip_ansi(text))
    if visible_len < target_width:
        return text + " " * (target_width - visible_len)
    if visible_len == target_width:
        return text
    # Truncate preserving ANSI sequences if ever needed
    out: list[str] = []
    count = 0
    i = 0
    while i < len(text) and count < target_width:
        if text[i] == "\x1b":
            m = ANSI_RE.match(text, i)
            if m:
                out.append(m.group(0))
                i = m.end()
                continue
        out.append(text[i])
        count += 1
        i += 1
    out.append(RESET)
    return "".join(out)


def is_maid_active(maid_idx: int, tick: int) -> bool:
    """Return True if maid (0..7) is on her active milking beat at this tick."""
    bar = (tick // 8) % 6
    step = tick % 8
    if bar < 2:
        # Alternating odd/even maids on quarter-note beats
        if step % 2 != 0:
            return False
        beat = step // 2
        return (maid_idx % 2) == (beat % 2)
    if bar < 4:
        # Cascading 8-maid wave
        return step == maid_idx
    # Tutti finale: all 8 milk together on beats 1 and 3
    return step in (0, 4)


def pattern_name(tick: int) -> str:
    """Return the current rhythmic pattern label."""
    bar = (tick // 8) % 6
    if bar < 2:
        return "Sync"
    if bar < 4:
        return "Wave"
    return "Tutti"


def compute_state(tick: int) -> tuple[list[int], int]:
    """Compute each stall's pail level (0..8) and total completed pails at tick."""
    # Stagger initial pail levels slightly so the herd looks lively from frame 0
    levels = [1 + (i % 4) for i in range(MAID_COUNT)]
    total_pails = 0
    for t in range(tick + 1):
        for i in range(MAID_COUNT):
            if is_maid_active(i, t):
                levels[i] += 1
                if levels[i] > 8:
                    levels[i] = 1
                    total_pails += 1
    return levels, total_pails


def render_stall(maid_idx: int, tick: int, pail_level: int) -> list[str]:
    """Render a 12-column by 6-row stall for one maid and her cow."""
    active = is_maid_active(maid_idx, tick)
    just_sparkled = active and pail_level == 1 and tick > 0
    dress = DRESS_COLORS[maid_idx]
    cow = COW_COLORS[maid_idx]

    badge_color = f"{BOLD}{YELLOW}" if active else GRAY
    badge = f"{badge_color}[{maid_idx + 1}]{RESET}"

    if active:
        note_sym = "♫" if (tick + maid_idx) % 2 == 0 else "♪"
        note = f"{BOLD}{CYAN}{note_sym}{RESET}"
    elif (tick + maid_idx) % 4 == 0:
        note = f"{DIM}{YELLOW}♪{RESET}"
    else:
        note = " "

    sparkle = f"{BOLD}{YELLOW}✦{RESET}" if just_sparkled else " "
    bonnet = f"{WHITE}_{RESET}"
    row0 = f"{badge} {note} {sparkle}   {bonnet} "

    horns = f"{cow}^__{RESET}{cow}^{RESET}"
    face = f"{YELLOW}(^){RESET}" if active else f"{YELLOW}(o){RESET}"
    row1 = f" {horns}    {face}"

    eyes = f"{cow}({WHITE}oo{cow}){RESET}"
    back = f"{cow}\\__ {RESET}"
    shoulders = f"{dress}/|\\{RESET}"
    row2 = f"{eyes}{back} {shoulders}"

    muzzle = f"{MAGENTA}(__){RESET}"
    udder = f"{MAGENTA}w{RESET}"
    tail = f"{cow}~{RESET}" if active else f"{cow}){RESET}"
    arm = f"{BOLD}{YELLOW}={RESET}{dress}|\\{RESET}" if active else f"{dress}/|\\{RESET}"
    row3 = f"{muzzle}{udder}{cow}_{tail} {arm} "

    legs = f"{cow}||{RESET}"
    stream = f"{BOLD}{WHITE}│{RESET}" if active else " "
    skirt = f"{dress}|\\{RESET}"
    row4 = f" {legs} {stream} {legs} {skirt} "

    hooves = f"{GRAY}^^{RESET}"
    fill_char = FILL_CHARS[pail_level]
    pail = f"{SILVER}[{BOLD}{WHITE}{fill_char}{RESET}{SILVER}]{RESET}"
    stool = f"{BROWN}/\\{RESET}"
    row5 = f" {hooves}{pail}{hooves} {stool} "

    return [pad_visible(r, 12) for r in (row0, row1, row2, row3, row4, row5)]


def box_row(inner: str, left: str = "│", right: str = "│") -> str:
    """Wrap inner content in box borders padded to exact WIDTH."""
    padded = pad_visible(inner, WIDTH - 2)
    return f"{GREEN}{left}{RESET}{padded}{GREEN}{right}{RESET}"


def render_frame(tick: int) -> str:
    """Render a complete 60x18 frame for the given tick."""
    levels, total_pails = compute_state(tick)
    stalls = [render_stall(i, tick, levels[i]) for i in range(MAID_COUNT)]

    lines: list[str] = []

    # Row 0: Title bar
    title_left = f"{GREEN}╭─ {BOLD}{YELLOW}✦ {RED}Day 8: {WHITE}Eight Maids a-Milking {YELLOW}✦{GREEN} "
    title_right = f" {CYAN}♫ 120 BPM {GREEN}─╮{RESET}"
    dash_count = WIDTH - len(strip_ansi(title_left)) - len(strip_ansi(title_right))
    lines.append(f"{title_left}{'─' * max(0, dash_count)}{title_right}")

    # Row 1: Festive barn rafters
    garland_parts = []
    for col in range(56):
        if col % 4 == (tick % 4):
            garland_parts.append(f"{BOLD}{YELLOW}*{RESET}")
        elif col % 4 == ((tick + 2) % 4):
            garland_parts.append(f"{RED}o{RESET}")
        else:
            garland_parts.append(f"{GREEN}~{RESET}")
    lines.append(box_row(f" {''.join(garland_parts)} "))

    # Rows 2..7: Top tier (stalls 1..4)
    for r in range(6):
        row_content = "  ".join(stalls[i][r] for i in range(4))
        lines.append(box_row(f"  {row_content}  "))

    # Row 8: Middle aisle with floating beat notes
    step = tick % 8
    aisle_chars = []
    for i in range(4):
        sym = "♫" if is_maid_active(i, tick) or is_maid_active(i + 4, tick) else "·"
        color = f"{BOLD}{CYAN}" if sym == "♫" else GRAY
        aisle_chars.append(f"     {color}{sym}{RESET}     ")
    aisle = "  ".join(aisle_chars)
    lines.append(box_row(f"  {aisle}  ", left="├", right="┤"))

    # Rows 9..14: Bottom tier (stalls 5..8)
    for r in range(6):
        row_content = "  ".join(stalls[i][r] for i in range(4, 8))
        lines.append(box_row(f"  {row_content}  "))

    # Row 15: Barn straw floor
    straw = f"{BROWN}," * 56
    lines.append(box_row(f" {straw} "))

    # Row 16: Rhythm bar & pail counter
    beat_dots = []
    for b in range(4):
        if step // 2 == b:
            beat_dots.append(f"{BOLD}{YELLOW}●{RESET}")
        else:
            beat_dots.append(f"{GRAY}○{RESET}")
    beat_str = " ".join(beat_dots)
    beat_lbl = BEAT_LABELS[step]
    pat = pattern_name(tick)
    status_left = f" {WHITE}Beat [{beat_str}{WHITE}] {CYAN}{beat_lbl} {GRAY}({pat:<5})"
    status_right = f"{WHITE}Pails: {BOLD}{YELLOW}{total_pails:>3}{RESET} "
    gap = (WIDTH - 2) - len(strip_ansi(status_left)) - len(strip_ansi(status_right))
    lines.append(box_row(f"{status_left}{' ' * max(1, gap)}{status_right}"))

    # Row 17: Footer
    footer_left = f"{GREEN}╰─ {GRAY}Ctrl+C to quit {GREEN}"
    footer_right = f" {YELLOW}♪ ♫ ♪ ♫ {GREEN}─╯{RESET}"
    footer_dash = WIDTH - len(strip_ansi(footer_left)) - len(strip_ansi(footer_right))
    lines.append(f"{footer_left}{'─' * max(0, footer_dash)}{footer_right}")

    return "\n".join(lines)


def run_once(tick: int = 50) -> None:
    """Print a single 60x18 color frame and exit."""
    print(render_frame(tick))


def run_animation(interval: float = 0.25) -> None:
    """Run the rhythmic milking animation until Ctrl+C."""
    tick = 0
    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    try:
        while True:
            frame = render_frame(tick)
            sys.stdout.write(HOME_CURSOR + frame)
            sys.stdout.flush()
            tick += 1
            time.sleep(interval)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """Entry point for CLI."""
    parser = argparse.ArgumentParser(
        description="Eight maids milking cows in rhythm (60x18 terminal scene)."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in color and exit.",
    )
    args = parser.parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
