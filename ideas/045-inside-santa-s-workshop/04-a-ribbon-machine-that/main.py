"""Santa's Workshop: Bow-O-Matic 3000 — a ribbon machine that ties bows."""

from __future__ import annotations

import argparse
import re
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

# ANSI escape helpers
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
MAGENTA = "\033[35m"
CYAN = "\033[36m"
WHITE = "\033[37m"

BRIGHT_RED = "\033[91m"
BRIGHT_GREEN = "\033[92m"
BRIGHT_YELLOW = "\033[93m"
BRIGHT_CYAN = "\033[96m"
BRIGHT_WHITE = "\033[97m"

HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_SCREEN = "\033[2J\033[H"
HOME_CURSOR = "\033[H"

ANSI_RE = re.compile(r"\033\[[0-9;?]*[A-Za-z]")


@dataclass(frozen=True)
class RibbonStyle:
    """Color and name for a ribbon spool."""

    name: str
    primary: str
    accent: str


RIBBON_STYLES: tuple[RibbonStyle, ...] = (
    RibbonStyle("CRIMSON", BRIGHT_RED, BRIGHT_YELLOW),
    RibbonStyle("HOLLY", BRIGHT_GREEN, BRIGHT_RED),
    RibbonStyle("GOLD", BRIGHT_YELLOW, BRIGHT_WHITE),
    RibbonStyle("FROST", BRIGHT_CYAN, BRIGHT_WHITE),
    RibbonStyle("PLUM", MAGENTA, BRIGHT_YELLOW),
)

PHASES: tuple[str, ...] = ("FEED", "LOOP", "CINCH", "SNIP", "CONVEY")


def visible_len(text: str) -> int:
    """Return the printable character length of text, ignoring ANSI codes."""
    return len(ANSI_RE.sub("", text))


def pad_row(content: str, width: int = WIDTH - 2) -> str:
    """Pad or trim a row's inner content to fit exactly inside the box."""
    vis = visible_len(content)
    if vis < width:
        return content + " " * (width - vis)
    if vis > width:
        # Strip ANSI only if truncation is needed so we never break escape sequences.
        plain = ANSI_RE.sub("", content)
        return plain[:width]
    return content


def box_line(inner: str, border_color: str = CYAN) -> str:
    """Wrap inner content in left/right double-line borders."""
    padded = pad_row(inner, WIDTH - 2)
    return f"{border_color}║{RESET}{padded}{border_color}║{RESET}"


def _spool_art(tick: int, style: RibbonStyle, feeding: bool) -> list[str]:
    """Render the 7-row left-side ribbon spool rack (12 visible cols)."""
    patterns = ("▓▒░", "▒░▓", "░▓▒")
    pat = patterns[tick % len(patterns)] if feeding else "▓▓▓"
    c = style.primary
    a = style.accent
    strand = f"{c}═══{RESET}" if feeding else f"{c}───{RESET}"
    rows = [
        f" {WHITE}┌───┐{RESET}",
        f" {WHITE}│{c}{pat}{WHITE}│{RESET}",
        f" {WHITE}│{a}{pat}{WHITE}│{RESET}{strand}{WHITE}(o){RESET}",
        f" {WHITE}│{c}{pat}{WHITE}│{RESET}",
        f" {WHITE}└───┘{RESET}",
        f"  {DIM}SPOOL{RESET}",
        f" {style.primary}{style.name:<7}{RESET}",
    ]
    return [pad_row(r, 12) for r in rows]


def _chamber_art(phase: str, sub: int, style: RibbonStyle) -> list[str]:
    """Render the 7-row central bow-tying chamber (27 visible cols)."""
    c = style.primary
    a = style.accent
    arm_l = f"{YELLOW}╔═►{RESET}"
    arm_r = f"{YELLOW}◄═╗{RESET}"

    if phase == "FEED":
        reach = min(15, 4 + sub * 3)
        ribbon = f"{c}{'═' * reach}{RESET}"
        pad = " " * (15 - reach)
        rows = [
            f"     {WHITE}║{BRIGHT_YELLOW}▼{WHITE}║{RESET}   {DIM}[FEEDING]{RESET}",
            f"     {WHITE}┌───┐{RESET}",
            "",
            f"{arm_l} {ribbon}{pad} {arm_r}",
            f"     {DIM}│   │{RESET}",
            "",
            "",
        ]
    elif phase == "LOOP":
        if sub < 3:
            rows = [
                f"     {WHITE}║{BRIGHT_YELLOW}▼{WHITE}║{RESET}   {DIM}[FOLDING]{RESET}",
                f"    {c}╭───╮   ╭───╮{RESET}",
                f"{arm_l} {c}│   ╰─┬─╯   │{RESET} {arm_r}",
                f"    {c}╰─────┴─────╯{RESET}",
                "",
                "",
                "",
            ]
        else:
            rows = [
                f"     {WHITE}║{BRIGHT_YELLOW}▼{WHITE}║{RESET}   {DIM}[SHAPING]{RESET}",
                f"    {c}╭────╮ ╭────╮{RESET}",
                f"{arm_l} {c}│ ╲  ╰┬╯  ╱ │{RESET} {arm_r}",
                f"    {c}╰──╲──┴──╱──╯{RESET}",
                f"        {c}╱   ╲{RESET}",
                "",
                "",
            ]
    elif phase == "CINCH":
        spark = f"{BRIGHT_YELLOW}*{RESET}" if sub % 2 == 0 else f"{BRIGHT_WHITE}+{RESET}"
        rows = [
            f"     {WHITE}║{BRIGHT_GREEN}▼{WHITE}║{RESET}  {BRIGHT_YELLOW}CINCHING!{RESET}",
            f"  {spark} {c}╭────╮ ╭────╮{RESET} {spark}",
            f"{arm_l} {c}│ ╲  ╰{a}◆{c}╯  ╱ │{RESET} {arm_r}",
            f"    {c}╰──╲──{a}█{c}──╱──╯{RESET}",
            f"       {c}╱     ╲{RESET}",
            f"  {spark}   {c}╱       ╲{RESET}   {spark}",
            "",
        ]
    elif phase == "SNIP":
        snip = f"{BRIGHT_WHITE}><{RESET}" if sub % 2 == 0 else f"{YELLOW}X {RESET}"
        rows = [
            f"  {snip} {WHITE}║{WHITE}▲{WHITE}║{RESET}  {BRIGHT_CYAN}SNIP & DROP{RESET}",
            "",
            f"    {c}╭────╮ ╭────╮{RESET}",
            f"    {c}│ ╲  ╰{a}◆{c}╯  ╱ │{RESET}",
            f"    {c}╰──╲──{a}█{c}──╱──╯{RESET}",
            f"       {c}╱     ╲{RESET}",
            f"      {c}╱       ╲{RESET}",
        ]
    else:
        # CONVEY: bow has dropped onto the belt below, chamber resets
        rows = [
            f"     {WHITE}║{DIM}▲{WHITE}║{RESET}   {DIM}[READY]{RESET}",
            "",
            f"{YELLOW}╔═{RESET}                   {YELLOW}═╗{RESET}",
            "",
            "",
            "",
            "",
        ]
    return [pad_row(r, 27) for r in rows]


def _bin_art(bows_done: int, style: RibbonStyle, highlight: bool) -> list[str]:
    """Render the 7-row right-side gift chute & bow box (18 visible cols)."""
    c = style.primary
    a = style.accent
    star = f"{BRIGHT_YELLOW}*{RESET}" if highlight else " "
    gift_bow = f"{c}╭─{a}◆{c}─╮{RESET}" if bows_done > 0 else "     "
    rows = [
        "",
        f"   {WHITE}┌──────────┐{RESET}",
        f"   {WHITE}│{RESET} {YELLOW}GIFT BOX{RESET} {WHITE}│{RESET}",
        f"   {WHITE}│{RESET}  {gift_bow}   {WHITE}│{RESET}",
        f"  {star}{WHITE}├────┬─────┤{RESET}{star}",
        f"   {WHITE}│{BRIGHT_GREEN}░░░░{BRIGHT_RED}│{BRIGHT_GREEN}░░░░░{WHITE}│{RESET}",
        f"   {WHITE}└────┴─────┘{RESET}",
    ]
    return [pad_row(r, 18) for r in rows]


def _conveyor_rows(
    phase: str, sub: int, tick: int, style: RibbonStyle, bows_done: int
) -> list[str]:
    """Render the 3-row conveyor belt with moving bow(s)."""
    c = style.primary
    a = style.accent
    belt_chars = ("═", "─", "═", "─")
    offset = tick % len(belt_chars)
    tread = "".join(belt_chars[(i + offset) % len(belt_chars)] for i in range(44))

    if phase == "CONVEY":
        pos = min(31, 8 + sub * 3)
        left = " " * pos
        top_bow = f"  {left}{c}╭─╮ ╭─╮{RESET}"
        mid_bow = f"  {left}{c}╰─{a}◆{c}─╯{RESET}"
    elif bows_done > 0:
        # Show a previously finished bow riding toward the gift box on the right.
        prev = RIBBON_STYLES[(RIBBON_STYLES.index(style) - 1) % len(RIBBON_STYLES)]
        pos = 31
        left = " " * pos
        top_bow = f"  {left}{prev.primary}╭─╮ ╭─╮{RESET}"
        mid_bow = f"  {left}{prev.primary}╰─{prev.accent}◆{prev.primary}─╯{RESET}"
    else:
        top_bow = ""
        mid_bow = ""

    belt_line = f" {WHITE}(o){YELLOW}{tread}{WHITE}(o){RESET}"
    return [
        f"  {pad_row(top_bow, 54)}  ",
        f"  {pad_row(mid_bow, 54)}  ",
        f"  {pad_row(belt_line, 54)}  ",
    ]


def _progress_bar(value: int, total: int, color: str) -> str:
    """Build a 5-cell progress bar."""
    filled = max(0, min(total, value))
    return f"{color}{'█' * filled}{DIM}{'░' * (total - filled)}{RESET}"


def render_frame(tick: int, bows_done: int, style_idx: int | None = None) -> list[str]:
    """Render a complete 60x18 frame as a list of 18 lines."""
    cycle_len = 32
    step = tick % cycle_len
    if step < 6:
        phase, sub = "FEED", step
    elif step < 12:
        phase, sub = "LOOP", step - 6
    elif step < 18:
        phase, sub = "CINCH", step - 12
    elif step < 23:
        phase, sub = "SNIP", step - 18
    else:
        phase, sub = "CONVEY", step - 23

    if style_idx is None:
        style = RIBBON_STYLES[(tick // cycle_len) % len(RIBBON_STYLES)]
    else:
        style = RIBBON_STYLES[style_idx % len(RIBBON_STYLES)]

    feeding = phase in ("FEED", "LOOP")
    spool = _spool_art(tick, style, feeding)
    chamber = _chamber_art(phase, sub, style)
    gift_bin = _bin_art(bows_done, style, highlight=(phase == "CONVEY" and sub >= 5))
    conveyor = _conveyor_rows(phase, sub, tick, style, bows_done)

    # Header (rows 0..2)
    top_border = f"{CYAN}╔{'═' * (WIDTH - 2)}╗{RESET}"
    title = (
        f" {BRIGHT_RED}*{RESET} {BOLD}{BRIGHT_WHITE}SANTA'S WORKSHOP{RESET}"
        f" {DIM}-{RESET} {BRIGHT_GREEN}BOW-O-MATIC 3000{RESET} {BRIGHT_RED}*{RESET}"
        f"   {WHITE}[BOWS:{BRIGHT_YELLOW}{bows_done:03d}{WHITE}]{RESET}"
    )
    mid_border = f"{CYAN}╠{'═' * (WIDTH - 2)}╣{RESET}"

    lines = [
        top_border,
        box_line(title),
        mid_border,
    ]

    # Machine chamber (rows 3..9)
    for i in range(7):
        row_content = f" {spool[i]}{chamber[i]}{gift_bin[i]}"
        lines.append(box_line(row_content))

    # Conveyor (rows 10..12)
    for row in conveyor:
        lines.append(box_line(row))

    # Control panel divider & status (rows 13..16)
    lines.append(f"{CYAN}╟{'─' * (WIDTH - 2)}╢{RESET}")

    tension = 2 + (sub % 4) if phase in ("LOOP", "CINCH") else 3
    tension_bar = _progress_bar(tension, 5, BRIGHT_GREEN)
    speed_bar = _progress_bar(4, 5, BRIGHT_CYAN)
    lamp = f"{BRIGHT_GREEN}●{RESET}" if tick % 2 == 0 else f"{GREEN}●{RESET}"

    panel_1 = (
        f" {lamp} {WHITE}PWR:{BRIGHT_GREEN}ON{RESET}"
        f"  {WHITE}TENSION:[{tension_bar}{WHITE}]{RESET}"
        f"  {WHITE}SPEED:[{speed_bar}{WHITE}]{RESET}"
        f"  {WHITE}PHASE:{BRIGHT_YELLOW}{phase:<6}{RESET}"
    )
    lines.append(box_line(panel_1))

    # Phase indicator strip
    pills = []
    for p in PHASES:
        if p == phase:
            pills.append(f"{BOLD}{BRIGHT_YELLOW}[{p}]{RESET}")
        else:
            pills.append(f"{DIM} {p} {RESET}")
    panel_2 = "  " + " ".join(pills) + f"   {DIM}Ctrl+C: quit{RESET}"
    lines.append(box_line(panel_2))

    # Spacer / workshop floor line (row 16) + bottom border (row 17)
    floor_stars = "  " + "  ".join(
        f"{BRIGHT_RED}*{RESET}" if (i + tick) % 2 == 0 else f"{BRIGHT_GREEN}*{RESET}"
        for i in range(18)
    )
    lines.append(box_line(floor_stars))
    lines.append(f"{CYAN}╚{'═' * (WIDTH - 2)}╝{RESET}")

    return lines


def print_once() -> None:
    """Print one finished hero frame (at CINCH climax) in color and exit."""
    # Tick 14 is right in the middle of CINCH with crimson & gold ribbon.
    frame = render_frame(tick=14, bows_done=12, style_idx=0)
    sys.stdout.write("\n".join(frame) + "\n")
    sys.stdout.flush()


def run_animation(fps: float = 7.0) -> None:
    """Run the endless ribbon-machine animation until Ctrl+C."""
    stop_requested = False

    def _handle_sigint(signum: int, frame: object) -> None:
        nonlocal stop_requested
        stop_requested = True

    old_handler = signal.signal(signal.SIGINT, _handle_sigint)
    tick = 0
    bows_done = 0
    delay = 1.0 / fps

    try:
        sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
        sys.stdout.flush()
        while not stop_requested:
            frame = render_frame(tick=tick, bows_done=bows_done)
            sys.stdout.write(HOME_CURSOR + "\n".join(frame) + "\n")
            sys.stdout.flush()
            if tick % 32 == 29:
                bows_done = (bows_done + 1) % 1000
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, old_handler)
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Santa's Workshop: A ribbon machine that ties bows."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for the ribbon machine program."""
    args = parse_args(argv)
    if args.once:
        print_once()
        return 0
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
