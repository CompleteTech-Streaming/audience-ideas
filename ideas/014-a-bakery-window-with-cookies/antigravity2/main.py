"""A bakery window with cookies that dance in a 60x18 terminal."""

from __future__ import annotations

import argparse
import re
import sys
import time

WIDTH = 60
HEIGHT = 18
FRAME_DELAY = 0.14

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

# ANSI colour helpers
RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

FG_RED = "\x1b[38;5;196m"
FG_DARK_RED = "\x1b[38;5;160m"
FG_CREAM = "\x1b[38;5;230m"
FG_GOLD = "\x1b[38;5;220m"
FG_AMBER = "\x1b[38;5;214m"
FG_BROWN = "\x1b[38;5;130m"
FG_COOKIE = "\x1b[38;5;179m"
FG_CHOC = "\x1b[38;5;94m"
FG_GREEN = "\x1b[38;5;40m"
FG_PINE = "\x1b[38;5;34m"
FG_CYAN = "\x1b[38;5;87m"
FG_PINK = "\x1b[38;5;212m"
FG_SNOW = "\x1b[38;5;195m"
FG_WOOD = "\x1b[38;5;94m"
FG_WARM_GRAY = "\x1b[38;5;244m"


def strip_ansi(text: str) -> str:
    """Return text without ANSI escape sequences."""
    return ANSI_RE.sub("", text)


def visible_len(text: str) -> int:
    """Return the visible character width of a line."""
    return len(strip_ansi(text))


def pad_visible(text: str, width: int) -> str:
    """Pad or trim a string with ANSI codes to exact visible width."""
    cur = visible_len(text)
    if cur < width:
        return text + " " * (width - cur)
    return text


def _snow_char(row: int, col_seed: int, frame: int) -> str:
    """Return a gentle falling snow character for outside the window."""
    pos = (row - frame + col_seed) % 9
    if pos == 0:
        return f"{FG_SNOW}*{RESET}"
    if pos == 4:
        return f"{DIM}{FG_SNOW}.{RESET}"
    return " "


def _awning_row(frame: int) -> str:
    """Render a red-and-cream striped bakery awning."""
    stripes = []
    shift = (frame // 4) % 2
    for i in range(28):
        if (i + shift) % 2 == 0:
            stripes.append(f"{FG_RED}▀▄{RESET}")
        else:
            stripes.append(f"{FG_CREAM}▀▄{RESET}")
    return "  " + "".join(stripes) + "  "


def _fairy_lights_row(frame: int) -> str:
    """Render twinkling fairy lights across the top of the window."""
    palette = [FG_RED, FG_GOLD, FG_GREEN, FG_CYAN, FG_PINK]
    bulbs = []
    for i in range(13):
        color = palette[(i + frame // 2) % len(palette)]
        glow = BOLD if (i + frame) % 3 == 0 else ""
        sym = "o" if (i + frame) % 2 == 0 else "*"
        bulbs.append(f"{glow}{color}{sym}{RESET}")
    inner = " ".join(["~"] + bulbs + ["~"])
    # 13 bulbs + 2 '~' = 15 items separated by 14 spaces -> 29 chars?
    # Let's compute exact visible width: 13*1 + 2*1 + 14*1 = 29.
    # Window interior width is 50 chars: pad nicely.
    pad_left = " " * 10
    pad_right = " " * 11
    return pad_left + inner + pad_right


def _music_notes_row(frame: int) -> str:
    """Render bobbing music notes and warm baking steam."""
    notes = ["♪", "♫", "♪", "♫"]
    slots = [" "] * 50
    note_positions = [
        (7, 0, FG_GOLD),
        (19, 1, FG_PINK),
        (31, 2, FG_CYAN),
        (42, 3, FG_GOLD),
    ]
    for base_x, idx, color in note_positions:
        bob = (frame + idx) % 4
        if bob in (0, 1):
            x = base_x + (1 if bob == 1 else 0)
            slots[x] = f"{BOLD}{color}{notes[idx]}{RESET}"

    # Warm steam wisps on upper left & right
    steam_char = "~" if frame % 2 == 0 else "s"
    slots[3] = f"{FG_WARM_GRAY}{steam_char}{RESET}"
    slots[46] = f"{FG_WARM_GRAY}{steam_char}{RESET}"
    return "".join(slots)


def _upper_shelf_row(row_idx: int, frame: int) -> str:
    """Render the upper rack with warm pastries and a hanging star."""
    if row_idx == 0:
        star_c = FG_GOLD if frame % 2 == 0 else FG_AMBER
        left_pastry = f"{FG_AMBER}(@){RESET} {FG_COOKIE}(~){RESET}"
        right_pastry = f"{FG_COOKIE}(~){RESET} {FG_AMBER}(@){RESET}"
        star = f"{BOLD}{star_c}★{RESET}"
        return pad_visible(
            f"  {left_pastry}" + " " * 15 + star + " " * 16 + f"{right_pastry}  ",
            50,
        )
    # Wooden upper shelf line (50 chars)
    return f"{FG_WOOD}" + "─" * 50 + f"{RESET}"


def _cookie_gingerbread(pose: int) -> list[str]:
    """Return 4 rows of visible width 9 for the gingerbread dancer."""
    c = FG_BROWN
    eye = FG_CREAM
    btn = FG_RED if pose % 2 == 0 else FG_GREEN
    if pose == 0:
        rows = [
            f"   {c}.-.{RESET}",
            f"  {c}({eye}^u^{c}){RESET}",
            f" {c}\\|{btn}*{c}|/{RESET}",
            f"   {c}/ >{RESET}",
        ]
    elif pose == 1:
        rows = [
            f"  {c}\\.-./{RESET}",
            f"  {c}({eye}^o^{c}){RESET}",
            f"   {c}|{btn}*{c}|{RESET}",
            f"  {c}/   \\{RESET}",
        ]
    elif pose == 2:
        rows = [
            f"   {c}.-.{RESET}",
            f"  {c}({eye}^v^{c}){RESET}",
            f"  {c}/|{btn}*{c}|\\{RESET}",
            f"  {c}< \\{RESET}",
        ]
    else:
        rows = [
            f"   {c}.-.{RESET}",
            f"  {c}({eye}*u*{c}){RESET}",
            f"  {c}~|{btn}*{c}|~{RESET}",
            f"   {c}| |{RESET}",
        ]
    return [pad_visible(r, 9) for r in rows]


def _cookie_choc_chip(pose: int) -> list[str]:
    """Return 4 rows of visible width 9 for the choc-chip cookie."""
    c = FG_COOKIE
    ch = FG_CHOC
    if pose == 0:
        rows = [
            f"  {c}.---.{RESET}",
            f"{c}\\({ch}o{c}^u^{ch}o{c})/{RESET}",
            f"  {c}`-{ch}o{c}-'{RESET}",
            f"   {c}/ \\{RESET}",
        ]
    elif pose == 1:
        rows = [
            f"  {c}.---.{RESET}",
            f"{c}/({ch}o{c}^o^{ch}o{c})\\{RESET}",
            f"  {c}`-{ch}o{c}-'{RESET}",
            f"  {c}<   >{RESET}",
        ]
    elif pose == 2:
        rows = [
            f"  {c}\\---/{RESET}",
            f" {c}({ch}o{c}^w^{ch}o{c}){RESET}",
            f"  {c}`-{ch}o{c}-'{RESET}",
            f"   {c}\\ /{RESET}",
        ]
    else:
        rows = [
            f"  {c}.---.{RESET}",
            f"{c}~({ch}o{c}*u*{ch}o{c})~{RESET}",
            f"  {c}`-{ch}o{c}-'{RESET}",
            f"   {c}| >{RESET}",
        ]
    return [pad_visible(r, 9) for r in rows]


def _cookie_star(pose: int) -> list[str]:
    """Return 4 rows of visible width 9 for the star sugar cookie."""
    g = FG_GOLD
    sp = FG_PINK if pose % 2 == 0 else FG_CYAN
    if pose == 0:
        rows = [
            f"   {g}/\\{RESET}",
            f"{g}<{sp}*{g}^u^{sp}*{g}>{RESET}",
            f"  {g}/  \\{RESET}",
            f"  {g}/  \\{RESET}",
        ]
    elif pose == 1:
        rows = [
            f"   {g}/\\{RESET}",
            f" {g}({sp}*{g}^o^{sp}*{g}){RESET}",
            f"  {g}/  \\{RESET}",
            f" {g}/    \\{RESET}",
        ]
    elif pose == 2:
        rows = [
            f"   {g}/\\{RESET}",
            f"{g}<{sp}*{g}^v^{sp}*{g}>{RESET}",
            f"  {g}/  \\{RESET}",
            f"   {g}< >{RESET}",
        ]
    else:
        rows = [
            f"   {g}/\\{RESET}",
            f"{g}~{sp}*{g}^u^{sp}*{g}~{RESET}",
            f"  {g}/  \\{RESET}",
            f"  {g}|  |{RESET}",
        ]
    return [pad_visible(r, 9) for r in rows]


def _cookie_tree(pose: int) -> list[str]:
    """Return 4 rows of visible width 9 for the pine-tree sugar cookie."""
    t = FG_PINE
    orn = FG_RED if pose % 2 == 0 else FG_GOLD
    star = f"{BOLD}{FG_GOLD}*{RESET}"
    if pose == 0:
        rows = [
            f"    {star}",
            f"   {t}/{orn}o{t}\\{RESET}",
            f" {t}\\(^u^)/{RESET}",
            f"   {FG_BROWN}/ \\{RESET}",
        ]
    elif pose == 1:
        rows = [
            f"    {star}",
            f"   {t}/{orn}o{t}\\{RESET}",
            f" {t}/(^o^)\\{RESET}",
            f"  {FG_BROWN}<   >{RESET}",
        ]
    elif pose == 2:
        rows = [
            f"   {star}",
            f"  {t}/{orn}o{t}\\{RESET}",
            f" {t}~(^v^)~{RESET}",
            f"   {FG_BROWN}\\ /{RESET}",
        ]
    else:
        rows = [
            f"    {star}",
            f"   {t}/{orn}o{t}\\{RESET}",
            f" {t}|(^u^)|{RESET}",
            f"   {FG_BROWN}| |{RESET}",
        ]
    return [pad_visible(r, 9) for r in rows]


def _dance_stage_rows(frame: int) -> list[str]:
    """Return 4 rows of the 50-char window interior with 4 dancing cookies."""
    p0 = frame % 4
    p1 = (frame + 1) % 4
    p2 = (frame + 2) % 4
    p3 = (frame + 3) % 4

    dancers = [
        _cookie_gingerbread(p0),
        _cookie_choc_chip(p1),
        _cookie_star(p2),
        _cookie_tree(p3),
    ]
    rows = []
    # 4 dancers * 9 chars = 36 chars. 14 spaces left -> 2 + 3 + 4 + 3 + 2 = 14
    for r in range(4):
        line = (
            "  "
            + dancers[0][r]
            + "   "
            + dancers[1][r]
            + "    "
            + dancers[2][r]
            + "   "
            + dancers[3][r]
            + "  "
        )
        rows.append(line)
    return rows


def render_frame(frame: int = 0) -> list[str]:
    """Render one 60x18 frame of the dancing-cookie bakery window."""
    lines: list[str] = []

    # Row 0: Top sign border
    lines.append(
        f"  {FG_WOOD}╔══════════════════════════════════════════════════════╗{RESET}  "
    )
    # Row 1: Bakery sign
    sign = f"{BOLD}{FG_GOLD}★  SUGAR & SPICE BAKERY  ★{RESET}"
    lines.append(
        f"  {FG_WOOD}║{RESET}              {sign}              {FG_WOOD}║{RESET}  "
    )
    # Row 2: Sign bottom / awning top
    lines.append(
        f"  {FG_WOOD}╠══════════════════════════════════════════════════════╣{RESET}  "
    )
    # Row 3: Striped awning
    lines.append(_awning_row(frame))

    # Helper to wrap 50-char window interior with snow + wooden window frame
    def wrap_window(row_idx: int, interior: str) -> str:
        sl = _snow_char(row_idx, 1, frame)
        sr = _snow_char(row_idx, 5, frame)
        return f" {sl} {FG_WOOD}║{RESET} {interior} {FG_WOOD}║{RESET} {sr} "

    # Row 4: Window top border (54 chars inside snow)
    sl4 = _snow_char(4, 1, frame)
    sr4 = _snow_char(4, 5, frame)
    lines.append(
        f" {sl4} {FG_WOOD}╔════════════════════════════════════════════════════╗{RESET} {sr4} "
    )

    # Row 5: Fairy lights
    lines.append(wrap_window(5, _fairy_lights_row(frame)))

    # Row 6: Music notes & steam
    lines.append(wrap_window(6, _music_notes_row(frame)))

    # Row 7: Upper rack pastries
    lines.append(wrap_window(7, _upper_shelf_row(0, frame)))

    # Row 8: Upper shelf
    lines.append(wrap_window(8, _upper_shelf_row(1, frame)))

    # Row 9: Extra headroom / music notes
    lines.append(wrap_window(9, _music_notes_row(frame + 2)))

    # Rows 10-13: 4 dancing cookies!
    for idx, stage_line in enumerate(_dance_stage_rows(frame)):
        lines.append(wrap_window(10 + idx, stage_line))

    # Row 14: Display counter top
    lines.append(
        wrap_window(
            14,
            f"{FG_AMBER}" + "═" * 50 + f"{RESET}",
        )
    )

    # Row 15: Window plaque
    plaque = f"{FG_CREAM}~ Freshly Baked & Dancing Daily ~{RESET}"
    lines.append(wrap_window(15, "        " + plaque + "         "))

    # Row 16: Window sill
    sl16 = _snow_char(16, 1, frame)
    sr16 = _snow_char(16, 5, frame)
    lines.append(
        f" {sl16} {FG_WOOD}╚════════════════════════════════════════════════════╝{RESET} {sr16} "
    )

    # Row 17: Snowy sidewalk & hint
    hint = f"{DIM}{FG_SNOW}  * .   Warm cookies dancing — Ctrl+C to leave   . *  {RESET}"
    lines.append(hint)

    return lines


def run_once(frame: int = 0) -> None:
    """Print a single finished frame and exit."""
    for line in render_frame(frame):
        sys.stdout.write(line + "\n")
    sys.stdout.flush()


def run_animation(delay: float = FRAME_DELAY) -> None:
    """Run the continuous bakery window animation until Ctrl+C."""
    sys.stdout.write("\x1b[?1049h\x1b[?25l")
    sys.stdout.flush()
    frame = 0
    try:
        while True:
            output = "\x1b[H" + "\n".join(render_frame(frame))
            sys.stdout.write(output)
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[?25h\x1b[?1049l\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line options."""
    parser = argparse.ArgumentParser(
        description="A bakery window with cookies that dance."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for the bakery window program."""
    args = parse_args(argv)
    if args.once:
        run_once(frame=0)
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
