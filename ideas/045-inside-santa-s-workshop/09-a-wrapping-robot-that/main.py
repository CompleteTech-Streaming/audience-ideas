"""Wrapping Robot in Santa's Workshop — a 60x18 terminal animation."""

from __future__ import annotations

import argparse
import re
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

# Standard ANSI foreground colours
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
BRIGHT_BLUE = "\033[94m"
BRIGHT_MAGENTA = "\033[95m"
BRIGHT_CYAN = "\033[96m"
BRIGHT_WHITE = "\033[97m"

ANSI_RE = re.compile(r"\033\[[0-9;]*m")


@dataclass(frozen=True)
class WrapTheme:
    """Colour scheme for wrapping paper and ribbon."""

    name: str
    paper: str
    pattern_char: str
    ribbon: str


THEMES = (
    WrapTheme("Holly Red", BRIGHT_RED, "░", BRIGHT_YELLOW),
    WrapTheme("Pine Green", BRIGHT_GREEN, "▒", BRIGHT_RED),
    WrapTheme("Frost Blue", BRIGHT_CYAN, "·", BRIGHT_WHITE),
    WrapTheme("Starlight Gold", BRIGHT_YELLOW, "░", BRIGHT_MAGENTA),
)

# Animation sequence: (phase_name, status_label, badge, duration_ticks)
PHASES = (
    ("ARRIVE", "Positioning gift on paper...", "SCAN", 5),
    ("FLAP_LEFT", "Folding left paper flap...", "FOLD", 5),
    ("FLAP_RIGHT", "Folding right paper flap...", "FOLD", 5),
    ("CREASE", "Creasing crisp corners...", "PRSS", 4),
    ("TAPE", "Snipping & taping seam...", "TAPE", 4),
    ("RIBBON", "Tying festive ribbon & bow...", "BOW!", 5),
    ("CELEBRATE", "Present wrapped! Ho ho ho!", "DONE", 7),
    ("SLIDE_OUT", "Sending gift to sleigh...", "NEXT", 4),
)


class Canvas:
    """Fixed-size 60x18 character + ANSI colour buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, text: str, color: str = "") -> None:
        """Draw a single-line string at (x, y), clipping to canvas bounds."""
        if y < 0 or y >= self.height:
            return
        for idx, ch in enumerate(text):
            cx = x + idx
            if 0 <= cx < self.width:
                self.chars[y][cx] = ch
                self.colors[y][cx] = color

    def render(self) -> str:
        """Render the canvas to an ANSI-coloured string."""
        lines: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            active_color = ""
            for x in range(self.width):
                col = self.colors[y][x]
                ch = self.chars[y][x]
                if col != active_color:
                    if active_color:
                        parts.append(RESET)
                    if col:
                        parts.append(col)
                    active_color = col
                parts.append(ch)
            if active_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def strip_ansi(text: str) -> str:
    """Remove ANSI escape sequences from text."""
    return ANSI_RE.sub("", text)


def _draw_header_and_lights(canvas: Canvas, tick: int, wrapped_count: int) -> None:
    """Draw the workshop banner and twinkling fairy lights."""
    banner = f" ❄ SANTA'S WORKSHOP ── WRAP-O-MATIC ── GIFTS: {wrapped_count:02d} ❄ "
    pad = max(0, (WIDTH - len(banner)) // 2)
    canvas.put(0, 0, " " * WIDTH, BRIGHT_WHITE)
    canvas.put(pad, 0, banner, BOLD + BRIGHT_CYAN)

    light_colors = (BRIGHT_RED, BRIGHT_GREEN, BRIGHT_YELLOW, BRIGHT_CYAN)
    for x in range(2, WIDTH - 2):
        if (x - 2) % 4 == 0:
            lit = (((x - 2) // 4) + tick) % 2 == 0
            bulb = "●" if lit else "○"
            col = light_colors[((x - 2) // 4 + tick // 2) % len(light_colors)]
            canvas.put(x, 1, bulb, col if lit else DIM + col)
        else:
            canvas.put(x, 1, "─", DIM + GREEN)


def _draw_workshop_props(canvas: Canvas, theme: WrapTheme) -> None:
    """Draw the wrapping paper roll on the left and ribbon spool on the right."""
    # Paper roll (left side)
    canvas.put(2, 7, "╭───╮", BRIGHT_WHITE)
    canvas.put(2, 8, "│" + theme.pattern_char * 3 + "│", theme.paper)
    canvas.put(2, 9, "│" + theme.pattern_char * 3 + "│", theme.paper)
    canvas.put(2, 10, "╰───╯", BRIGHT_WHITE)
    canvas.put(7, 10, "──", theme.paper)
    canvas.put(2, 11, "PAPER", DIM + WHITE)

    # Ribbon spool & tape dispenser (right side)
    canvas.put(52, 7, "╭───╮", BRIGHT_YELLOW)
    canvas.put(52, 8, "│═⋈═│", theme.ribbon)
    canvas.put(52, 9, "╰───╯", BRIGHT_YELLOW)
    canvas.put(51, 10, "RIBBON", DIM + WHITE)
    canvas.put(52, 11, "▄[○]▄", DIM + CYAN)


def _draw_robot(canvas: Canvas, phase: str, badge: str, tick: int) -> None:
    """Draw the wrapping robot with expressive eyes and articulated arms."""
    cx = 26  # Left edge of 9-char robot head/body (centered around x=30)

    # Antenna (row 2)
    if phase == "CELEBRATE":
        ant_char = "★" if tick % 2 == 0 else "✦"
        ant_col = BRIGHT_YELLOW
    else:
        ant_char = "●" if tick % 2 == 0 else "○"
        ant_col = BRIGHT_RED if phase in ("CREASE", "TAPE") else BRIGHT_GREEN
    canvas.put(cx + 4, 2, ant_char, ant_col)

    # Head (rows 3-5)
    if phase == "CELEBRATE":
        eyes = "^   ^"
        eye_col = BRIGHT_GREEN
    elif phase in ("CREASE", "TAPE"):
        eyes = ">   <"
        eye_col = BRIGHT_YELLOW
    elif phase in ("FLAP_LEFT", "FLAP_RIGHT"):
        eyes = "o   o"
        eye_col = BRIGHT_CYAN
    else:
        eyes = "•   •"
        eye_col = BRIGHT_CYAN

    canvas.put(cx, 3, "╭───┴───╮", BRIGHT_CYAN)
    canvas.put(cx, 4, "│ ", BRIGHT_CYAN)
    canvas.put(cx + 2, 4, eyes, BOLD + eye_col)
    canvas.put(cx + 7, 4, " │", BRIGHT_CYAN)
    canvas.put(cx, 5, "╰──┬─┬──╯", BRIGHT_CYAN)

    # Torso (rows 6-8), leaving row 9 clear for the gift bow!
    badge_str = f"[{badge[:4]:^4}]"
    canvas.put(cx, 6, "╭──┴─┴──╮", BRIGHT_BLUE)
    canvas.put(cx, 7, "│", BRIGHT_BLUE)
    canvas.put(cx + 1, 7, f" {badge_str} ", BOLD + BRIGHT_YELLOW)
    canvas.put(cx + 8, 7, "│", BRIGHT_BLUE)
    canvas.put(cx, 8, "╰───────╯", BRIGHT_BLUE)

    # Articulated arms depending on phase
    arm_col = BRIGHT_WHITE
    claw_col = BRIGHT_YELLOW
    if phase == "CELEBRATE":
        # Arms raised in joy!
        canvas.put(cx - 3, 5, "╲", claw_col)
        canvas.put(cx - 2, 6, "╲", arm_col)
        canvas.put(cx - 1, 7, "─", arm_col)
        canvas.put(cx + 9, 7, "─", arm_col)
        canvas.put(cx + 10, 6, "╱", arm_col)
        canvas.put(cx + 11, 5, "╱", claw_col)
    elif phase == "FLAP_LEFT":
        # Left arm reaches down to fold left flap
        canvas.put(cx - 4, 7, "╭───", arm_col)
        canvas.put(cx - 5, 8, "╱", arm_col)
        canvas.put(cx - 5, 9, "│", arm_col)
        canvas.put(cx - 5, 10, "▼", claw_col)
        canvas.put(cx + 9, 7, "───╮", arm_col)
        canvas.put(cx + 13, 8, "│", claw_col)
    elif phase == "FLAP_RIGHT":
        # Right arm reaches down to fold right flap
        canvas.put(cx - 4, 7, "╭───", arm_col)
        canvas.put(cx - 4, 8, "│", claw_col)
        canvas.put(cx + 9, 7, "───╮", arm_col)
        canvas.put(cx + 13, 8, "╲", arm_col)
        canvas.put(cx + 13, 9, "│", arm_col)
        canvas.put(cx + 13, 10, "▼", claw_col)
    elif phase in ("CREASE", "TAPE"):
        # Both arms press down onto the box
        canvas.put(cx - 3, 7, "╭──", arm_col)
        canvas.put(cx - 3, 8, "│", arm_col)
        canvas.put(cx - 3, 9, "│", arm_col)
        canvas.put(cx - 3, 10, "▼", claw_col)
        canvas.put(cx + 9, 7, "──╮", arm_col)
        canvas.put(cx + 11, 8, "│", arm_col)
        canvas.put(cx + 11, 9, "│", arm_col)
        canvas.put(cx + 11, 10, "▼", claw_col)
    else:
        # Neutral / ready pose
        canvas.put(cx - 3, 7, "╭──", arm_col)
        canvas.put(cx - 3, 8, "╰", claw_col)
        canvas.put(cx + 9, 7, "──╮", arm_col)
        canvas.put(cx + 11, 8, "╯", claw_col)


def _draw_gift_and_paper(
    canvas: Canvas, phase: str, theme: WrapTheme, tick: int
) -> None:
    """Draw the gift, folding paper flaps, tape, ribbon, and sparkles."""
    # Base box centered around x=30 (columns 25..35, width 11)
    bx = 25
    if phase == "ARRIVE":
        bx = 16 + min(9, tick * 2)
    elif phase == "SLIDE_OUT":
        bx = 25 + tick * 4

    # Toy/gift box before being covered
    if phase in ("ARRIVE", "FLAP_LEFT", "FLAP_RIGHT"):
        # Flat paper sheet underneath
        if phase == "ARRIVE":
            canvas.put(20, 12, "▄" * 21, theme.paper)
        elif phase == "FLAP_LEFT":
            # Left wing folding up
            canvas.put(21, 10, "╲", theme.paper)
            canvas.put(22, 11, "╲", theme.paper)
            canvas.put(23, 12, "▄" * 18, theme.paper)
        elif phase == "FLAP_RIGHT":
            # Left covered, right wing folding up
            canvas.put(25, 10, "╭─────", theme.paper)
            canvas.put(25, 11, "│" + theme.pattern_char * 4, theme.paper)
            canvas.put(37, 10, "╱", theme.paper)
            canvas.put(36, 11, "╱", theme.paper)
            canvas.put(25, 12, "▄" * 12, theme.paper)

        # Visible inner gift (wooden toy box)
        if phase == "ARRIVE":
            canvas.put(bx, 10, "┌─────────┐", YELLOW)
            canvas.put(bx, 11, "│  ★ TOY  │", BRIGHT_YELLOW)
            canvas.put(bx, 12, "└─────────┘", YELLOW)
        elif phase == "FLAP_LEFT":
            canvas.put(25, 10, "┌─────────┐", YELLOW)
            canvas.put(25, 11, "│  ★ TOY  │", BRIGHT_YELLOW)
        elif phase == "FLAP_RIGHT":
            canvas.put(30, 10, "─────┐", YELLOW)
            canvas.put(30, 11, "TOY  │", BRIGHT_YELLOW)
    else:
        # Fully paper-wrapped parcel (CREASE, TAPE, RIBBON, CELEBRATE, SLIDE_OUT)
        p = theme.pattern_char
        canvas.put(bx, 10, "╭─────────╮", theme.paper)
        canvas.put(bx, 11, f"│{p * 9}│", theme.paper)
        canvas.put(bx, 12, "╰─────────╯", theme.paper)

        if phase == "TAPE":
            canvas.put(bx + 4, 10, "═══", BRIGHT_WHITE)
            canvas.put(bx + 2, 9, "*snip!*", BRIGHT_CYAN)

        if phase in ("RIBBON", "CELEBRATE", "SLIDE_OUT"):
            # Vertical & horizontal ribbon + bow
            canvas.put(bx + 4, 9, "╭⋈╮", BOLD + theme.ribbon)
            canvas.put(bx + 5, 10, "│", BOLD + theme.ribbon)
            canvas.put(bx + 1, 11, "────┼────", BOLD + theme.ribbon)
            canvas.put(bx + 5, 12, "│", BOLD + theme.ribbon)

        if phase == "CELEBRATE":
            spark_a = "✦" if tick % 2 == 0 else "✧"
            spark_b = "✧" if tick % 2 == 0 else "✦"
            canvas.put(bx - 3, 9, spark_a, BRIGHT_YELLOW)
            canvas.put(bx + 13, 9, spark_b, BRIGHT_YELLOW)
            canvas.put(bx - 2, 11, spark_b, BRIGHT_CYAN)
            canvas.put(bx + 12, 11, spark_a, BRIGHT_CYAN)


def _draw_workbench_and_footer(
    canvas: Canvas, phase_idx: int, status_label: str, tick: int
) -> None:
    """Draw the workbench, conveyor belt, progress bar, and footer."""
    canvas.put(1, 13, "═" * (WIDTH - 2), BRIGHT_YELLOW)

    # Conveyor rollers
    offset = tick % 4
    belt = "".join("●" if (x + offset) % 4 == 0 else "─" for x in range(WIDTH - 4))
    canvas.put(2, 14, "[" + belt + "]", DIM + WHITE)

    # Progress bar on row 15
    total = len(PHASES)
    filled = int(((phase_idx + 1) / total) * 12)
    bar = "█" * filled + "░" * (12 - filled)
    canvas.put(2, 15, "[", WHITE)
    canvas.put(3, 15, bar, BRIGHT_GREEN)
    canvas.put(15, 15, f"] {status_label}", BRIGHT_WHITE)

    # Decorative snow floor + exit hint
    canvas.put(0, 16, " ·  *  ·  *  ·  *  ·  *  ·  *  ·  *  ·  *  ·  *  ·  *  ·  * ", DIM + CYAN)
    canvas.put(2, 17, "Wrap-O-Matic 3000", BOLD + GREEN)
    canvas.put(20, 17, "│", DIM + WHITE)
    canvas.put(22, 17, "Santa's Toy & Gift Line", WHITE)
    canvas.put(46, 17, "│ Ctrl+C exit", DIM + WHITE)


def build_frame(
    phase_idx: int,
    tick: int,
    wrapped_count: int,
    theme_idx: int = 0,
) -> Canvas:
    """Build a single 60x18 frame for the given animation state."""
    phase, status_label, badge, _ = PHASES[phase_idx % len(PHASES)]
    theme = THEMES[theme_idx % len(THEMES)]

    canvas = Canvas(WIDTH, HEIGHT)
    _draw_header_and_lights(canvas, tick, wrapped_count)
    _draw_workshop_props(canvas, theme)
    _draw_robot(canvas, phase, badge, tick)
    _draw_gift_and_paper(canvas, phase, theme, tick)
    _draw_workbench_and_footer(canvas, phase_idx % len(PHASES), status_label, tick)
    return canvas


def render_once() -> str:
    """Return one finished celebratory picture in colour (at most 60x18)."""
    celebrate_idx = next(i for i, p in enumerate(PHASES) if p[0] == "CELEBRATE")
    canvas = build_frame(
        phase_idx=celebrate_idx,
        tick=0,
        wrapped_count=1,
        theme_idx=0,
    )
    return canvas.render()


def run_animation(frame_delay: float = 0.18) -> None:
    """Run the endless terminal animation until Ctrl+C."""
    sys.stdout.write("\033[?25l\033[2J\033[H")
    sys.stdout.flush()
    wrapped_count = 0
    theme_idx = 0
    tick = 0

    try:
        while True:
            for phase_idx, (phase_name, _, _, duration) in enumerate(PHASES):
                if phase_name == "CELEBRATE":
                    wrapped_count += 1
                for step_tick in range(duration):
                    frame = build_frame(
                        phase_idx=phase_idx,
                        tick=tick,
                        wrapped_count=wrapped_count,
                        theme_idx=theme_idx,
                    ).render()
                    sys.stdout.write("\033[H" + frame)
                    sys.stdout.flush()
                    tick += 1
                    time.sleep(frame_delay)
            theme_idx = (theme_idx + 1) % len(THEMES)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(f"\033[?25h{RESET}\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="A wrapping robot that folds paper in Santa's workshop."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        print(render_once())
        return 0

    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
