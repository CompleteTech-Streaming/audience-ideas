"""A squirrel in speed skating — Winter Animal Games terminal scene."""

from __future__ import annotations

import argparse
import re
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18

# ANSI color helpers
RESET = "\033[0m"
BOLD = "\033[1m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_SCREEN = "\033[H\033[2J"
HOME_CURSOR = "\033[H"

C_BORDER = "\033[38;5;75m"      # crisp winter blue
C_TITLE = "\033[1;38;5;220m"    # gold
C_SNOW = "\033[38;5;255m"       # bright white
C_SKY = "\033[38;5;117m"        # pale sky blue
C_PINE = "\033[38;5;34m"        # evergreen
C_PINE_TIP = "\033[38;5;159m"   # snow-dusted tip
C_FLAG_A = "\033[38;5;196m"     # red pennant
C_FLAG_B = "\033[38;5;220m"     # gold pennant
C_BOARD = "\033[38;5;111m"      # rink board blue
C_ICE = "\033[38;5;159m"        # ice cyan-white
C_ICE_DARK = "\033[38;5;81m"    # ice glint
C_SQUIRREL = "\033[38;5;166m"   # warm chestnut orange-brown
C_TAIL = "\033[38;5;130m"       # deeper squirrel brown
C_BELLY = "\033[38;5;223m"      # cream belly / face
C_SCARF = "\033[1;38;5;196m"    # bright red racing scarf
C_BIB = "\033[1;38;5;226m"      # yellow #10 bib
C_SKATE = "\033[1;38;5;252m"    # steel skate blades
C_SPRAY = "\033[1;38;5;195m"    # ice spray
C_SPEED = "\033[38;5;123m"      # speed lines
C_HUD = "\033[38;5;252m"        # light grey HUD text
C_ACCENT = "\033[1;38;5;82m"    # bright green pace bar
C_DIM = "\033[38;5;244m"        # muted text

ANSI_RE = re.compile(r"\033\[[0-9;]*m")


def visible_len(text: str) -> int:
    """Return the printable character width of a string with ANSI codes."""
    return len(ANSI_RE.sub("", text))


def pad_line(text: str, width: int = WIDTH) -> str:
    """Pad or truncate plain/ANSI text to fit within width visible columns."""
    vlen = visible_len(text)
    if vlen < width:
        return text + " " * (width - vlen)
    if vlen == width:
        return text
    # Truncate carefully preserving ANSI codes
    out: list[str] = []
    count = 0
    i = 0
    while i < len(text) and count < width:
        if text[i] == "\033":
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


def _scroll_pattern(pattern: str, offset: int, width: int = WIDTH) -> str:
    """Repeat and slice a pattern with horizontal scrolling."""
    if not pattern:
        return " " * width
    n = len(pattern)
    start = offset % n
    doubled = pattern * ((width // n) + 3)
    return doubled[start : start + width]


# Four-frame speed-skating squirrel sprite (each row is 26 visible chars)
# Drawn with fluffy tail on left, aerodynamic skater facing right.
SQUIRREL_FRAMES = [
    # Frame 0: Right leg push-off, left leg gliding
    [
        "    .---.     /\\ /\\       ",
        "   /  ~  \\   ( o .o)>     ",
        "  (  ( )  )__/  v  /===~  ",
        "   \\  `-'   / #10 /  ~~   ",
        "    `--.____/ /   \\       ",
        "      ===\\_/_  \\__\\=== *· ",
    ],
    # Frame 1: Low aerodynamic glide, scarf streaming
    [
        "     .---.     /\\ /\\      ",
        "    /  ~  \\   ( o .o)>    ",
        "   (  ( )  )__/  v  /====~",
        "    \\  `-'   / #10 /   ~  ",
        "     `--.____/ /  /       ",
        "       ===\\_/_===\\_/_  ·  ",
    ],
    # Frame 2: Left leg push-off, right leg forward
    [
        "    .---.     /\\ /\\       ",
        "   /  ~  \\   ( o .o)>     ",
        "  (  ( )  )__/  v  /==~~  ",
        "   \\  `-'   / #10 /  ~    ",
        "    `--.____/ \\   \\       ",
        "     *· ===\\__ \\_/_===    ",
    ],
    # Frame 3: Power stride with extra ice spray
    [
        "     .---.     /\\ /\\      ",
        "    /  ~  \\   ( o .o)>    ",
        "   (  ( )  )__/  v  /====~",
        "    \\  `-'   / #10 /  ~~  ",
        "     `--.____/ /  /       ",
        "    *· ===\\_/_  \\__\\=== · ",
    ],
]

COMMENTARY = [
    "Nutmeg the Squirrel carves the inside curve!",
    "Fluffy tail tucked tight for maximum aerodynamics!",
    "Blades humming across the mirror-smooth winter ice!",
    "Crowd goes wild as Nutmeg hits top acorn speed!",
]


def _colorize_sprite_row(row_idx: int, raw: str) -> str:
    """Apply rich ANSI colors to one row of the squirrel sprite."""
    # Split regions by character index for clean coloring:
    # 0..12: tail, 13..20: body/head/bib, 21..25: scarf/spray
    if row_idx == 0:
        tail = raw[:12]
        ears = raw[12:]
        return f"{C_TAIL}{tail}{C_SQUIRREL}{ears}{RESET}"
    if row_idx == 1:
        tail = raw[:12]
        face = raw[12:]
        return f"{C_TAIL}{tail}{C_BELLY}{face}{RESET}"
    if row_idx == 2:
        tail = raw[:11]
        body = raw[11:19]
        scarf = raw[19:]
        return f"{C_TAIL}{tail}{C_SQUIRREL}{body}{C_SCARF}{scarf}{RESET}"
    if row_idx == 3:
        tail = raw[:11]
        bib_part = raw[11:19]
        scarf = raw[19:]
        bib_colored = bib_part.replace("#10", f"{C_BIB}#10{C_SQUIRREL}")
        return f"{C_TAIL}{tail}{C_SQUIRREL}{bib_colored}{C_SCARF}{scarf}{RESET}"
    if row_idx == 4:
        return f"{C_SQUIRREL}{raw}{RESET}"
    # Row 5: skate blades + ice spray
    out = raw
    out = out.replace("*", f"{C_SPRAY}*{C_SKATE}")
    out = out.replace("·", f"{C_SPRAY}·{C_SKATE}")
    return f"{C_SKATE}{out}{RESET}"


def render_frame(tick: int = 0) -> list[str]:
    """Render a single 60x18 frame for the given animation tick."""
    frame_idx = tick % len(SQUIRREL_FRAMES)
    sprite = SQUIRREL_FRAMES[frame_idx]

    # Simulated race progress (loops smoothly every 80 ticks)
    race_tick = tick % 80
    lap = 1 if race_tick < 40 else 2
    elapsed = 6.2 + (race_tick * 0.18)
    speed = 36 + ((tick * 3 + 5) % 7)
    progress = int((race_tick / 79) * 10)
    bar = "█" * progress + "░" * (10 - progress)

    # Slight horizontal bobbing for the skater
    bob_offsets = [18, 20, 21, 19]
    skater_x = bob_offsets[frame_idx]

    # Row 0-2: Header box (60 cols)
    title_text = " WINTER ANIMAL GAMES · 500m SPEED SKATING "
    dash_fill = 58 - 1 - len(title_text)
    row0 = (
        f"{C_BORDER}┌─{C_TITLE}{title_text}{C_BORDER}"
        f"{'─' * dash_fill}┐{RESET}"
    )
    snow_l = "*" if tick % 2 == 0 else "·"
    snow_r = "·" if tick % 2 == 0 else "*"
    hud_left = (
        f" {C_SNOW}{snow_l} {C_HUD}LAP {lap}/2   "
        f"TIME {elapsed:04.1f}s   "
        f"{speed} km/h   "
        f"PACE [{C_ACCENT}{bar}{C_HUD}]"
    )
    hud_right = f"{C_SNOW}{snow_r} "
    hud_pad = 58 - visible_len(hud_left) - visible_len(hud_right)
    row1 = (
        f"{C_BORDER}│{hud_left}{' ' * max(0, hud_pad)}"
        f"{hud_right}{C_BORDER}│{RESET}"
    )
    row2 = f"{C_BORDER}└{'─' * 58}┘{RESET}"

    # Row 3: Snowflakes & distant mountain/skyline
    sky_pat = "  ·    *       ·    *       ·      *    ·     *   "
    sky_line = _scroll_pattern(sky_pat, tick // 2, WIDTH)
    row3 = f"{C_SKY}{sky_line}{RESET}"

    # Row 4: Snow-dusted pines & colorful stadium pennants
    pine_pat = "  /\\    ▲    /\\   ▼   /\\    ▲    /\\   ▼   /\\  "
    pine_raw = _scroll_pattern(pine_pat, tick, WIDTH)
    pine_colored = (
        pine_raw.replace("/\\", f"{C_PINE_TIP}/\\{C_PINE}")
        .replace("▲", f"{C_FLAG_A}▲{C_PINE}")
        .replace("▼", f"{C_FLAG_B}▼{C_PINE}")
    )
    row4 = f"{C_PINE}{pine_colored}{RESET}"

    # Row 5: Lower pine boughs & snowbanks
    bank_pat = " /▓▓\\  ─┴─  /▓▓\\ ─┴─ /▓▓\\  ─┴─  /▓▓\\ ─┴─ /▓▓\\ "
    bank_raw = _scroll_pattern(bank_pat, tick, WIDTH)
    row5 = f"{C_PINE}{bank_raw}{RESET}"

    # Row 6: Rink upper rail with scrolling distance markers
    rail_pat = "════ 100m ════════ 200m ════════ 300m ════════ 400m "
    rail_raw = _scroll_pattern(rail_pat, tick * 2, WIDTH)
    row6 = f"{C_BOARD}{rail_raw}{RESET}"

    # Row 7: Upper ice lane
    ice_top_pat = "  ·     ─       ·      ──       ·     ─      ·    "
    ice_top = _scroll_pattern(ice_top_pat, tick * 3, WIDTH)
    row7 = f"{C_ICE}{ice_top}{RESET}"

    # Rows 8-13: Main skating lane with speed lines behind + clear ice ahead
    ice_rows: list[str] = []
    wake_patterns = [
        " ══  ──     ═══   ──    ═   ──    ══   ─   ",
        "   ──   ═══    ──    ══   ─    ═══   ──    ",
        " ═   ───   ══    ──   ═══   ─   ══   ──    ",
        "   ══   ─    ═══   ──    ═   ──   ═══   ─  ",
        " ──   ═══   ─    ══   ──   ═══   ─   ══    ",
        "   ·   ~~~    ·    ~~~   ·    ~~~   ·   ~~ ",
    ]
    ahead_patterns = [
        "      ·             ·             ·        ",
        "  ·          ·            ·             ·  ",
        "        ·            ·            ·        ",
        "    ·          ·            ·           ·  ",
        "         ·           ·            ·        ",
        "  ─        ·     ─        ·     ─        · ",
    ]
    for idx in range(6):
        wake_raw = _scroll_pattern(wake_patterns[idx], tick * 3, skater_x)
        ahead_raw = _scroll_pattern(
            ahead_patterns[idx], tick * 3, WIDTH - skater_x - 26
        )
        sprite_colored = _colorize_sprite_row(idx, sprite[idx])
        line = (
            f"{C_SPEED}{wake_raw}"
            f"{sprite_colored}"
            f"{C_ICE}{ahead_raw}{RESET}"
        )
        ice_rows.append(line)

    # Row 14: Foreground ice glints
    glint_pat = "─ · ─── · ──── · ── · ──── · ─── · ──── · ── · "
    glint_raw = _scroll_pattern(glint_pat, tick * 4, WIDTH)
    row14 = f"{C_ICE_DARK}{glint_raw}{RESET}"

    # Row 15: Lower rink board
    row15 = f"{C_BOARD}{'═' * WIDTH}{RESET}"

    # Row 16: Live commentary
    msg = COMMENTARY[(tick // 12) % len(COMMENTARY)]
    row16 = f" {C_TITLE}» {C_SNOW}{msg}{RESET}"

    # Row 17: Controls / lane info
    row17 = f" {C_DIM}[Ctrl+C] Exit rink                 Lane 1 · Clear Ice{RESET}"

    lines = [
        row0,
        row1,
        row2,
        row3,
        row4,
        row5,
        row6,
        row7,
        *ice_rows,
        row14,
        row15,
        row16,
        row17,
    ]
    return [pad_line(line, WIDTH) for line in lines[:HEIGHT]]


def print_once(tick: int = 55) -> None:
    """Print one finished 60x18 picture in colour and exit."""
    frame = render_frame(tick)
    sys.stdout.write("\n".join(frame) + "\n")
    sys.stdout.flush()


def run_animation(fps: float = 10.0) -> None:
    """Run the continuous speed-skating animation until Ctrl+C."""
    stop = False

    def _handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, _handle_sigint)
    signal.signal(signal.SIGTERM, _handle_sigint)

    delay = 1.0 / fps
    tick = 0
    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    try:
        while not stop:
            frame = render_frame(tick)
            sys.stdout.write(HOME_CURSOR + "\n".join(frame))
            sys.stdout.flush()
            tick += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """Entry point for CLI execution."""
    parser = argparse.ArgumentParser(
        description="A squirrel in speed skating (Winter Animal Games)."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished 60x18 picture in colour and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        print_once()
        return 0

    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
