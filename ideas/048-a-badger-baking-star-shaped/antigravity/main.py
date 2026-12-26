"""A badger baking star-shaped cookies — terminal animation & --once picture."""

from __future__ import annotations

import argparse
import re
import sys
import time

WIDTH = 60
HEIGHT = 18

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

# ANSI colour helpers
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

BLACK_GRAY = "\033[90m"
RED = "\033[91m"
DARK_RED = "\033[31m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
GOLD = "\033[33m"
DARK_BLUE = "\033[34m"
MAGENTA = "\033[95m"
CYAN = "\033[96m"
WHITE = "\033[97m"


def visible_len(text: str) -> int:
    """Return the printable character width of a string without ANSI codes."""
    return len(ANSI_RE.sub("", text))


def colour(text: str, code: str) -> str:
    """Wrap text in an ANSI colour code and reset."""
    return f"{code}{text}{RESET}"


def truncate_ansi(text: str, max_width: int) -> str:
    """Truncate a string containing ANSI codes to max_width visible chars."""
    out: list[str] = []
    vis = 0
    i = 0
    while i < len(text) and vis < max_width:
        if text[i] == "\x1b":
            m = ANSI_RE.match(text, i)
            if m:
                out.append(m.group(0))
                i = m.end()
                continue
        out.append(text[i])
        vis += 1
        i += 1
    out.append(RESET)
    return "".join(out)


def fit_col(text: str, width: int) -> str:
    """Pad or truncate ANSI text to exact visible width."""
    vlen = visible_len(text)
    if vlen < width:
        return text + " " * (width - vlen)
    if vlen > width:
        return truncate_ansi(text, width)
    return text


def pad_row(inner: str, border_code: str = GOLD) -> str:
    """Frame a 58-column inner row with box borders to total 60 columns."""
    return f"{border_code}║{RESET}{fit_col(inner, WIDTH - 2)}{border_code}║{RESET}"


def render_lights(tick: int) -> str:
    """Render the twinkling festive fairy lights and bakery banner (58 chars)."""
    palette = [RED, YELLOW, GREEN, CYAN, MAGENTA]
    bulbs_left = [
        colour("✦" if (i + tick) % 2 == 0 else "•", palette[(i + tick) % len(palette)])
        for i in range(5)
    ]
    bulbs_right = [
        colour("•" if (i + tick) % 2 == 0 else "✦", palette[(i + tick + 2) % len(palette)])
        for i in range(5)
    ]
    left_str = " ".join(bulbs_left)  # 9
    right_str = " ".join(bulbs_right)  # 9
    title = colour("BADGER'S STAR COOKIE BAKE", BOLD + YELLOW)  # 25
    return f"  {left_str}     {title}     {right_str}  "


def render_frame(tick: int, once: bool = False) -> list[str]:
    """Render a single 60x18 frame for the given animation tick."""
    # Phase cycles every 8 ticks across 4 baking steps (32-tick loop)
    phase = 3 if once else (tick // 8) % 4
    sub = 0 if once else tick % 8

    blink = (not once) and (tick % 19 == 0)
    ear_bob = (not once) and (tick % 4 in (1, 2))
    rolling = phase == 0 and (sub % 2 == 1)
    stamping = phase == 1 and (sub % 2 == 1)

    # Steam wisps above oven
    steam_sets = [
        ("~", "∼", "˚"),
        ("∼", "˚", "~"),
        ("˚", "~", "∼"),
        ("~", "˚", "∼"),
    ]
    s1, s2, s3 = steam_sets[0 if once else (tick // 2) % 4]

    # Twinkling stars in the winter window
    w_star1 = colour("✦" if tick % 4 < 2 else "·", YELLOW)
    w_star2 = colour("·" if tick % 4 < 2 else "✦", CYAN)
    w_snow = colour("*" if tick % 3 == 0 else "·", WHITE)

    # Oven glow (11 inner chars) & cookies inside oven (11 inner chars)
    glow_chars = ["▒▒▓▓▒▒▓▓▒▒▓", "▓▓▒▒▓▓▒▒▓▓▒", "▒▒▓▓▓▓▓▓▒▒▓", "▓▓▓▓▒▒▓▓▓▓▒"]
    glow_str = glow_chars[0 if once else tick % 4]
    glow_col = RED if (tick % 2 == 0 or once) else YELLOW

    if phase == 2:
        oven_cookies = f" {colour('☆', WHITE)}   {colour('✦', YELLOW)}   {colour('☆', WHITE)} "
    else:
        oven_cookies = f" {colour('★', YELLOW)}   {colour('✦', GOLD)}   {colour('★', YELLOW)} "

    # Badger face & hat
    eye_l = colour("─", WHITE) if blink else colour("●", WHITE)
    eye_r = colour("─", WHITE) if blink else colour("●", WHITE)
    ear_l = colour("▄", BLACK_GRAY) + colour("▀", WHITE)
    ear_r = colour("▀", WHITE) + colour("▄", BLACK_GRAY)
    if ear_bob:
        ear_l = colour("▀", WHITE) + colour("▄", BLACK_GRAY)
        ear_r = colour("▄", BLACK_GRAY) + colour("▀", WHITE)

    # Badger paws / tool (shown in middle column above counter)
    if phase == 0:
        tool_line = (
            colour("═══", GOLD) + colour("╪", DARK_RED) + colour("═══", GOLD)
            if rolling
            else colour(" ══", GOLD) + colour("╪", DARK_RED) + colour("══ ", GOLD)
        )
        puff = colour("·", WHITE) if rolling else " "
    elif phase == 1:
        tool_line = (
            f" {colour('✦', CYAN)} {colour('☆', YELLOW)} {colour('✦', CYAN)} "
            if stamping
            else f" {colour('☆', YELLOW)} {colour('✦', CYAN)} {colour('☆', YELLOW)} "
        )
        puff = colour("°", WHITE) if stamping else " "
    else:
        tool_line = f" {colour('★', YELLOW)} {colour('✦', GOLD)} {colour('★', YELLOW)} "
        puff = colour("✦", YELLOW) if (tick % 2 == 0 or once) else " "

    # Dough / cookie tray on counter (15 chars wide, 13 inner)
    if phase == 0:
        tray_top = colour("╭─────────────╮", GOLD)
        tray_mid = f"{colour('│', GOLD)} {colour('░░░░░░░░░░░', YELLOW)} {colour('│', GOLD)}"
        tray_bot = colour("╰─────────────╯", GOLD)
    elif phase == 1:
        tray_top = colour("╭─────────────╮", GOLD)
        tray_mid = (
            f"{colour('│', GOLD)} "
            f"{colour('☆', YELLOW)}  {colour('✦', CYAN)}  {colour('☆', YELLOW)}  {colour('✦', WHITE)}"
            f" {colour('│', GOLD)}"
        )
        tray_bot = colour("╰─────────────╯", GOLD)
    else:
        tray_top = colour("┌─────────────┐", BLACK_GRAY)
        tray_mid = (
            f"{colour('│', BLACK_GRAY)}  "
            f"{colour('★', YELLOW)} {colour('✦', RED)} {colour('★', GOLD)} {colour('✦', GREEN)} {colour('★', YELLOW)}"
            f"  {colour('│', BLACK_GRAY)}"
        )
        tray_bot = colour("└─────────────┘", BLACK_GRAY)

    # Lower counter baked star tray (17 chars wide, 15 inner)
    spr1 = colour("✦", RED if tick % 2 == 0 else CYAN)
    spr2 = colour("✦", GREEN if tick % 2 == 0 else MAGENTA)
    baked_top = colour("╭───────────────╮", BLACK_GRAY)
    baked_mid = (
        colour("│", BLACK_GRAY)
        + f" {colour('★', YELLOW)}  {spr1}  {colour('★', GOLD)}  {spr2}  {colour('★', YELLOW)} "
        + colour("│", BLACK_GRAY)
    )
    baked_bot = colour("╰───────────────╯", BLACK_GRAY)

    # Status message (row 18, <= 60 visible chars)
    if once:
        status = (
            f" {colour('★', YELLOW)} "
            + colour("Fresh star-shaped cookies, warm from the oven!", BOLD + WHITE)
            + f" {colour('★', YELLOW)}"
        )
    else:
        statuses = [
            f" {colour('✦', YELLOW)} Rolling out sweet honey dough...       {colour('(Ctrl+C quit)', DIM)}",
            f" {colour('☆', CYAN)} Cutting star-shaped cookies!          {colour('(Ctrl+C quit)', DIM)}",
            f" {colour('★', RED)} Baking stars in the warm brick oven.. {colour('(Ctrl+C quit)', DIM)}",
            f" {colour('★', GREEN)} Cooling golden star cookies!          {colour('(Ctrl+C quit)', DIM)}",
        ]
        status = statuses[phase]

    # 3 fixed-width columns: left=18, mid=23, right=17 -> 58 inner
    L, M, R = 18, 23, 17
    top_border = colour("╔" + "═" * (WIDTH - 2) + "╗", GOLD)
    bot_border = colour("╚" + "═" * (WIDTH - 2) + "╝", GOLD)

    rows: list[str] = [
        top_border,
        pad_row(render_lights(tick)),
        pad_row(
            fit_col(f"     {colour('.───.', WHITE)}", L)
            + fit_col(f"   {colour('┌─────────┐', DARK_BLUE)}", M)
            + fit_col(f"     {colour('┌───┐', DARK_RED)} {colour(s1, CYAN)}", R)
        ),
        pad_row(
            fit_col(f"    {colour('(     )', WHITE)}", L)
            + fit_col(f"   {colour('│', DARK_BLUE)} {w_star1}  {w_snow}  {w_star2} {colour('│', DARK_BLUE)}", M)
            + fit_col(f"     {colour('│', DARK_RED)}{colour('░░░', BLACK_GRAY)}{colour('│', DARK_RED)}  {colour(s2, WHITE)}", R)
        ),
        pad_row(
            fit_col(f"   {colour('(_______)', WHITE)}", L)
            + fit_col(f"   {colour('│', DARK_BLUE)}   {colour('✦', YELLOW)}   {w_snow} {colour('│', DARK_BLUE)}", M)
            + fit_col(f" {colour('┌───┴───┴───┐', DARK_RED)} {colour(s3, CYAN)}", R)
        ),
        pad_row(
            fit_col(f"   {ear_l}     {ear_r}", L)
            + fit_col(f"   {colour('└─────────┘', DARK_BLUE)}", M)
            + fit_col(f" {colour('│', DARK_RED)}   {colour('OVEN', BOLD + YELLOW)}    {colour('│', DARK_RED)}", R)
        ),
        pad_row(
            fit_col(f"  {colour('/', WHITE)} {colour('▓', BLACK_GRAY)}{eye_l}   {eye_r}{colour('▓', BLACK_GRAY)} {colour('\\', WHITE)} {puff}", L)
            + fit_col(f"    {colour('★', YELLOW)}   {colour('✦', GOLD)}   {colour('★', YELLOW)}", M)
            + fit_col(f" {colour('├───────────┤', DARK_RED)}", R)
        ),
        pad_row(
            fit_col(f" {colour('(', WHITE)}  {colour('▀▄', BLACK_GRAY)} {colour('▾', BLACK_GRAY)} {colour('▄▀', BLACK_GRAY)}  {colour(')', WHITE)}", L)
            + fit_col(f"  {tray_top}", M)
            + fit_col(f" {colour('│', DARK_RED)}{oven_cookies}{colour('│', DARK_RED)}", R)
        ),
        pad_row(
            fit_col(f"  {colour('\\', WHITE)}  {colour('`───\'', WHITE)}  {colour('/', WHITE)}", L)
            + fit_col(f"  {tray_mid}", M)
            + fit_col(f" {colour('├───────────┤', DARK_RED)}", R)
        ),
        pad_row(
            fit_col(f" {colour('__', BLACK_GRAY)}{colour('│', RED)}{colour('───────', WHITE)}{colour('│', RED)}{colour('__', BLACK_GRAY)}", L)
            + fit_col(f"  {tray_bot}", M)
            + fit_col(f" {colour('│', DARK_RED)}{colour(glow_str, glow_col)}{colour('│', DARK_RED)}", R)
        ),
        pad_row(
            fit_col(f"{colour('/', BLACK_GRAY)}  {colour('│', RED)}   {colour('★', YELLOW)}   {colour('│', RED)}  {colour('\\', BLACK_GRAY)}", L)
            + fit_col(f"      {tool_line}", M)
            + fit_col(f" {colour('├───────────┤', DARK_RED)}", R)
        ),
        pad_row(
            fit_col(f"{colour('(', BLACK_GRAY)}  {colour('│', RED)}{colour('_______', WHITE)}{colour('│', RED)}  {colour(')', BLACK_GRAY)}", L)
            + fit_col(f"    {colour('═╧═══════╧═', GOLD)}", M)
            + fit_col(f" {colour('│', DARK_RED)} {colour('[=]', BLACK_GRAY)}   {colour('(o)', YELLOW)} {colour('│', DARK_RED)}", R)
        ),
        pad_row(
            colour("═══╧═══════╧═══════════╧═══════╧═════════╧═══════════╧════", GOLD)
        ),
        pad_row(
            fit_col(f"  {colour('┌───────┐', WHITE)}", L)
            + fit_col(f"  {colour('★', YELLOW)} {colour('STAR', BOLD + WHITE)} {colour('COOKIES', BOLD + GOLD)} {colour('★', YELLOW)}", M)
            + fit_col(baked_top, R)
        ),
        pad_row(
            fit_col(f"  {colour('│', WHITE)}{colour('FLOUR', DIM + WHITE)}  {colour('│', WHITE)}", L)
            + fit_col(f"  {colour('✦', CYAN)}  {colour('☆', YELLOW)}  {colour('✦', GREEN)}  {colour('☆', RED)}  {colour('✦', MAGENTA)}", M)
            + fit_col(baked_mid, R)
        ),
        pad_row(
            fit_col(f"  {colour('└───────┘', WHITE)}", L)
            + fit_col("", M)
            + fit_col(baked_bot, R)
        ),
        bot_border,
        fit_col(status, WIDTH).rstrip(),
    ]
    return rows


def run_once() -> None:
    """Print one finished colour picture (<= 60x18) and exit."""
    frame = render_frame(tick=0, once=True)
    sys.stdout.write("\n".join(frame) + "\n")
    sys.stdout.flush()


def run_animation(fps: float = 7.0) -> None:
    """Run the endless terminal animation until Ctrl+C."""
    delay = 1.0 / fps
    tick = 0
    sys.stdout.write("\033[?25l\033[2J")
    sys.stdout.flush()
    try:
        while True:
            frame = render_frame(tick=tick, once=False)
            sys.stdout.write("\033[H" + "\n".join(frame))
            sys.stdout.flush()
            tick = (tick + 1) % 3200
            time.sleep(delay)
    except (KeyboardInterrupt, BrokenPipeError):
        pass
    finally:
        sys.stdout.write(f"{RESET}\033[?25h\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="A badger baking star-shaped cookies in the terminal."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    args = parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
