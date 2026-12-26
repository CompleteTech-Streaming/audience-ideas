"""A teddy bear conducting a brass band of toys in the terminal."""

from __future__ import annotations

import argparse
import signal
import sys
import time

WIDTH = 60
HEIGHT = 18
INNER_W = WIDTH - 2
INNER_H = HEIGHT - 2

# ANSI colour helpers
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
BRIGHT_BLUE = "\033[94m"
BRIGHT_MAGENTA = "\033[95m"
BRIGHT_CYAN = "\033[96m"
BRIGHT_WHITE = "\033[97m"

HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
CLEAR_SCREEN = "\033[2J"
CURSOR_HOME = "\033[H"


class Canvas:
    """Fixed-size 2D character and colour buffer."""

    def __init__(self, width: int = INNER_W, height: int = INNER_H) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, text: str, color: str = "") -> None:
        """Draw a single-line string at (x, y), clipping to canvas bounds."""
        if not (0 <= y < self.height):
            return
        for i, ch in enumerate(text):
            cx = x + i
            if 0 <= cx < self.width:
                self.chars[y][cx] = ch
                self.colors[y][cx] = color

    def put_sprite(
        self,
        x: int,
        y: int,
        lines: list[str],
        color: str = "",
        transparent: str = " ",
    ) -> None:
        """Draw multi-line sprite; spaces are transparent by default."""
        for dy, line in enumerate(lines):
            cy = y + dy
            if not (0 <= cy < self.height):
                continue
            for dx, ch in enumerate(line):
                cx = x + dx
                if 0 <= cx < self.width and ch != transparent:
                    self.chars[cy][cx] = ch
                    self.colors[cy][cx] = color

    def render_row(self, y: int, use_color: bool = True) -> str:
        """Render a single inner row with optional ANSI colour codes."""
        row_chars = self.chars[y]
        if not use_color:
            return "".join(row_chars)

        row_colors = self.colors[y]
        parts: list[str] = []
        active_color = ""
        for ch, col in zip(row_chars, row_colors):
            if col != active_color:
                if active_color:
                    parts.append(RESET)
                if col:
                    parts.append(col)
                active_color = col
            parts.append(ch)
        if active_color:
            parts.append(RESET)
        return "".join(parts)


def _draw_garland(canvas: Canvas, tick: int) -> None:
    """Draw festive top fairy lights that twinkle on the beat."""
    light_colors = [BRIGHT_RED, BRIGHT_YELLOW, BRIGHT_GREEN, BRIGHT_CYAN]
    for x in range(1, INNER_W - 1, 3):
        phase = (x // 3 + tick) % 4
        ch = "✦" if phase == 0 else ("*" if phase == 2 else "·")
        col = light_colors[(x // 3 + tick // 2) % len(light_colors)]
        canvas.put(x, 0, ch, col)
        if x + 2 < INNER_W - 1:
            canvas.put(x + 1, 0, "─", GREEN)
            canvas.put(x + 2, 0, "─", GREEN)


def _draw_notes(canvas: Canvas, tick: int) -> None:
    """Draw animated musical notes rising from the brass instruments."""
    beat = tick % 4
    sources = [
        (8, BRIGHT_YELLOW),
        (19, BRIGHT_CYAN),
        (39, BRIGHT_MAGENTA),
        (50, BRIGHT_GREEN),
    ]
    note_glyphs = ["♪", "♫", "♬", "♩"]
    for idx, (sx, base_col) in enumerate(sources):
        y1 = 3 - ((tick + idx) % 3)
        x1 = sx + ((tick + idx) % 3) - 1
        glyph1 = note_glyphs[(tick + idx) % len(note_glyphs)]
        canvas.put(x1, y1, glyph1, base_col)

        if (beat + idx) % 2 == 0:
            y2 = 2 - ((tick + idx + 1) % 2)
            x2 = sx + (2 if idx < 2 else -2)
            glyph2 = note_glyphs[(tick + idx + 2) % len(note_glyphs)]
            canvas.put(x2, y2, glyph2, BRIGHT_WHITE if beat == 0 else base_col)


def _draw_soldier(canvas: Canvas, x: int, y: int, beat: int) -> None:
    """Draw Toy Soldier playing a gleaming brass trumpet."""
    lift = -1 if beat == 0 else 0
    sy = y + lift
    # Tall shako hat with gold plume
    canvas.put(x + 2, sy, "✦", BRIGHT_YELLOW)
    canvas.put(x + 1, sy + 1, "▄█▄", BRIGHT_BLUE)
    # Face
    face = "(•o•)" if beat in (0, 1) else "(•_•)"
    canvas.put(x, sy + 2, face, BRIGHT_WHITE)
    # Red tunic + brass trumpet
    canvas.put(x, sy + 3, "/[█]", BRIGHT_RED)
    bell = "═══►" if beat == 0 else "═══╤"
    canvas.put(x + 4, sy + 3, bell, BRIGHT_YELLOW)
    if beat == 0:
        canvas.put(x + 8, sy + 3, "✦", BRIGHT_WHITE)
    # Boots planted on stage (y + 5 = row 10); legs connect when lifted
    if lift == -1:
        canvas.put(x + 1, y + 4, "│ │", BRIGHT_BLUE)
    feet = " d b " if beat % 2 == 0 else " b d "
    canvas.put(x, y + 5, feet, BRIGHT_BLUE)


def _draw_robot(canvas: Canvas, x: int, y: int, beat: int) -> None:
    """Draw Wind-up Robot playing a slide trombone."""
    lift = -1 if beat == 2 else 0
    sy = y + lift
    # Blinking antenna
    ant_col = BRIGHT_RED if beat % 2 == 0 else BRIGHT_YELLOW
    canvas.put(x + 3, sy, "✦", ant_col)
    canvas.put(x + 3, sy + 1, "│", CYAN)
    # Robot head
    eyes = "[o_o]" if beat != 1 else "[o_O]"
    canvas.put(x + 1, sy + 2, eyes, BRIGHT_CYAN)
    # Wind-up key + metal body + brass trombone slide
    canvas.put(x, sy + 3, "~", BRIGHT_YELLOW)
    canvas.put(x + 1, sy + 3, "[▓]", CYAN)
    slide = "══╦═╗" if beat in (1, 2) else "══╦╗ "
    canvas.put(x + 4, sy + 3, slide, BRIGHT_YELLOW)
    # Legs & feet
    canvas.put(x + 2, y + 4, "│ │", CYAN)
    feet = " ╝ ╚ " if beat % 2 == 0 else " ╚ ╝ "
    canvas.put(x + 1, y + 5, feet, CYAN)


def _draw_teddy_conductor(canvas: Canvas, x: int, y: int, beat: int) -> None:
    """Draw the Teddy Bear Conductor on a raised red-and-gold podium."""
    # Bear ears & head (never overlaps podium)
    canvas.put(x + 1, y, "()___()", YELLOW)
    face = "( ^Y^ )" if beat == 0 else "( •Y• )"
    canvas.put(x + 1, y + 1, face, BRIGHT_YELLOW)

    # Tuxedo torso + bright red bow-tie
    canvas.put(x + 1, y + 2, "╭", WHITE)
    canvas.put(x + 2, y + 2, "▓", WHITE)
    canvas.put(x + 3, y + 2, "─", WHITE)
    canvas.put(x + 4, y + 2, "∞", BRIGHT_RED)
    canvas.put(x + 5, y + 2, "─", WHITE)
    canvas.put(x + 6, y + 2, "▓", WHITE)
    canvas.put(x + 7, y + 2, "╮", WHITE)

    # Animated conducting arms & baton (4/4 pattern)
    if beat == 0:  # Downbeat: baton strikes down-right
        canvas.put(x, y + 2, "/", YELLOW)
        canvas.put(x + 8, y + 2, "\\", YELLOW)
        canvas.put(x + 9, y + 3, "\\", BRIGHT_WHITE)
        canvas.put(x + 10, y + 3, "✦", BRIGHT_YELLOW)
    elif beat == 1:  # Left sweep
        canvas.put(x, y + 2, "─", YELLOW)
        canvas.put(x + 8, y + 2, "/", YELLOW)
        canvas.put(x + 9, y + 1, "/", BRIGHT_WHITE)
    elif beat == 2:  # Right sweep
        canvas.put(x, y + 2, "\\", YELLOW)
        canvas.put(x + 8, y + 2, "─", YELLOW)
        canvas.put(x + 9, y + 2, "─✦", BRIGHT_WHITE)
    else:  # Upbeat: baton high
        canvas.put(x, y + 1, "\\", YELLOW)
        canvas.put(x + 8, y + 1, "/", YELLOW)
        canvas.put(x + 9, y, "/", BRIGHT_WHITE)
        canvas.put(x + 10, y - 1, "✦", BRIGHT_YELLOW)

    # Podium (y + 3 .. y + 5, sitting on stage floor y = 11)
    canvas.put(x + 1, y + 3, "╭─────╮", BRIGHT_YELLOW)
    canvas.put(x + 1, y + 4, "│ ♫ ♩ │", BRIGHT_RED)
    canvas.put(x, y + 5, "╭┴─────┴╮", YELLOW)


def _draw_snowman(canvas: Canvas, x: int, y: int, beat: int) -> None:
    """Draw Toy Snowman playing a big golden tuba."""
    lift = -1 if beat == 2 else 0
    sy = y + lift
    # Top hat
    canvas.put(x + 4, sy + 1, "▄█▄", BRIGHT_MAGENTA)
    # Carrot nose face
    face = "(•O•)" if beat == 2 else "(•>•)"
    canvas.put(x + 3, sy + 2, face, BRIGHT_WHITE)
    # Big brass tuba + round tummy
    tuba_col = BRIGHT_YELLOW if beat in (0, 2) else YELLOW
    canvas.put(x, sy + 3, "╔══", tuba_col)
    canvas.put(x + 3, sy + 3, "(▓▓)", BRIGHT_WHITE)
    canvas.put(x, sy + 4, "╚═", tuba_col)
    if beat == 2:
        canvas.put(x - 1, sy + 3, "✦", BRIGHT_YELLOW)
    # Boots
    canvas.put(x + 3, y + 5, " d b ", BRIGHT_MAGENTA)


def _draw_bunny(canvas: Canvas, x: int, y: int, beat: int) -> None:
    """Draw Plush Bunny playing a curled French horn."""
    lift = -1 if beat == 3 else 0
    sy = y + lift
    # Bunny ears
    ears = "(\\ /)" if beat % 2 == 0 else "(\\|/)"
    canvas.put(x + 2, sy + 1, ears, BRIGHT_MAGENTA)
    # Face
    canvas.put(x + 2, sy + 2, "(•.•)", BRIGHT_WHITE)
    # Curled French horn + plush body
    horn_col = BRIGHT_YELLOW if beat in (0, 3) else YELLOW
    canvas.put(x, sy + 3, "◄═", horn_col)
    canvas.put(x + 2, sy + 3, "(▓▓)", BRIGHT_MAGENTA)
    canvas.put(x + 6, sy + 3, "○", horn_col)
    # Legs & feet
    canvas.put(x + 2, y + 4, " │ │ ", BRIGHT_MAGENTA)
    feet = " d b " if beat % 2 == 0 else " b d "
    canvas.put(x + 2, y + 5, feet, BRIGHT_MAGENTA)


def _draw_stage(canvas: Canvas, tick: int) -> None:
    """Draw stage floor, footlights, holiday gifts, and fanfare text."""
    beat = tick % 4

    # Stage floor planks at y = 11
    canvas.put(0, 11, "═" * INNER_W, YELLOW)

    # Footlights at y = 12
    for x in range(3, INNER_W - 3, 6):
        lit = (x // 6 + tick) % 2 == 0
        col = BRIGHT_YELLOW if lit else DIM + YELLOW
        canvas.put(x, 12, "(•)", col)

    # Holiday gifts along the front of the stage at y = 13..14
    gifts = [
        (2, "[♦]", BRIGHT_RED, "─┬─", BRIGHT_YELLOW),
        (10, "[♣]", BRIGHT_GREEN, "─┬─", BRIGHT_RED),
        (45, "[★]", BRIGHT_CYAN, "─┬─", BRIGHT_YELLOW),
        (53, "[♦]", BRIGHT_MAGENTA, "─┬─", BRIGHT_GREEN),
    ]
    for gx, box, bcol, ribbon, rcol in gifts:
        canvas.put(gx, 13, ribbon, rcol)
        canvas.put(gx, 14, box, bcol)

    # Dynamic brass fanfare caption in the center of the stage apron
    captions = [
        "♪  OOM - PAH - PAH !  ♪",
        "♫  TOOT - TOOT - BRASS! ♫",
        "♬  TA - DA !  *CLANG!* ♬",
        "♩  READY... AND... PLAY! ♩",
    ]
    cap = captions[beat]
    cx = (INNER_W - len(cap)) // 2
    canvas.put(cx, 13, cap, BRIGHT_WHITE if beat == 0 else BRIGHT_CYAN)

    # Subtle bottom stage trim at y = 15
    sub = "~ * ~  Christmas Toy Orchestra  ~ * ~"
    sx = (INNER_W - len(sub)) // 2
    canvas.put(sx, 15, sub, GREEN)


def render_frame(tick: int = 0, use_color: bool = True) -> list[str]:
    """Render one complete 60x18 frame as a list of 18 lines."""
    beat = tick % 4
    bar = (tick // 4) % 99 + 1

    canvas = Canvas(INNER_W, INNER_H)

    _draw_garland(canvas, tick)
    _draw_notes(canvas, tick)

    # 5 band members across the stage (feet/podium base at y=10, floor at y=11)
    _draw_soldier(canvas, 3, 5, beat)
    _draw_robot(canvas, 14, 5, beat)
    _draw_teddy_conductor(canvas, 25, 5, beat)
    _draw_snowman(canvas, 37, 5, beat)
    _draw_bunny(canvas, 48, 5, beat)

    _draw_stage(canvas, tick)

    # Top and bottom 60-col borders
    title = " TEDDY'S TOY BRASS BAND "
    left_bar = "─ ★ ──"
    right_fill = INNER_W - len(left_bar) - len(title) - 6
    top_inner = f"{left_bar}{title}{'─' * right_fill}✦ ♪ ♫ "
    if use_color:
        top_line = (
            f"{BRIGHT_YELLOW}╭{GREEN}{left_bar}"
            f"{BOLD}{BRIGHT_WHITE}{title}{RESET}"
            f"{GREEN}{'─' * right_fill}"
            f"{BRIGHT_YELLOW}✦ ♪ ♫ ╮{RESET}"
        )
    else:
        top_line = f"╭{top_inner}╮"

    status_left = " ♪ Jingle Brass ♪ "
    status_right = f" [Bar {bar:02d} · Beat {beat + 1}/4] · Ctrl+C "
    mid_dashes = INNER_W - len(status_left) - len(status_right)
    if use_color:
        bot_line = (
            f"{BRIGHT_YELLOW}╰{BRIGHT_CYAN}{status_left}"
            f"{GREEN}{'─' * mid_dashes}"
            f"{WHITE}{status_right}{BRIGHT_YELLOW}╯{RESET}"
        )
    else:
        bot_line = f"╰{status_left}{'─' * mid_dashes}{status_right}╯"

    lines = [top_line]
    border_v = f"{BRIGHT_YELLOW}│{RESET}" if use_color else "│"
    for y in range(INNER_H):
        lines.append(f"{border_v}{canvas.render_row(y, use_color=use_color)}{border_v}")
    lines.append(bot_line)
    return lines


def main(argv: list[str] | None = None) -> int:
    """Entry point for CLI execution."""
    parser = argparse.ArgumentParser(
        description="A teddy bear conducting a brass band of toys."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one coloured frame and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        # Tick 0 is the lively downbeat frame
        print("\n".join(render_frame(tick=0, use_color=True)))
        return 0

    stop = False

    def _handle_sigterm(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGTERM, _handle_sigterm)

    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    tick = 0
    try:
        while not stop:
            frame = "\n".join(render_frame(tick=tick, use_color=True))
            sys.stdout.write(CURSOR_HOME + frame)
            sys.stdout.flush()
            tick += 1
            time.sleep(0.32)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
