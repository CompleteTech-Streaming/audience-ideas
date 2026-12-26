#!/usr/bin/env python3
"""A choir of snowmen singing under a streetlamp."""

from __future__ import annotations

import argparse
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

# 256-color ANSI palette
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_SCREEN = "\x1b[2J\x1b[H"
HOME_CURSOR = "\x1b[H"

BG_NIGHT = 17       # deep midnight blue
BG_CONE = 235       # slightly warmer dark tint under streetlamp
BG_SNOW = 254       # bright snow ground
BG_SNOW_LIT = 229   # warm golden snow under lamp

FG_STAR = 229
FG_MOON = 222
FG_SNOW = 255
FG_SNOW_DIM = 153
FG_LAMP_METAL = 242
FG_LAMP_GLOW = 220
FG_LAMP_CORE = 226
FG_BODY = 255
FG_OUTLINE = 195
FG_EYE = 16
FG_NOSE = 208
FG_COAL = 236
FG_BOOK = 223
FG_NOTE_1 = 220
FG_NOTE_2 = 117
FG_NOTE_3 = 213
FG_GROUND_TEXT = 110
FG_LYRIC = 222

CAROLS = [
    "Silent night, snowy night, all is calm and bright...",
    "Fa-la-la-la-la! Voices ring beneath the golden lamp!",
    "Let it snow, let it glow, four snowmen sing in harmony!",
    "Winter carols fill the air, joyful music everywhere!",
]


@dataclass(frozen=True)
class SnowmanSpec:
    """Configuration for one singing snowman in the choir."""

    name: str
    center_x: int
    base_y: int
    height_offset: int
    hat_type: str
    scarf_color: int
    hat_color: int
    phase: int


SNOWMEN = [
    SnowmanSpec("Bass", center_x=8, base_y=14, height_offset=0, hat_type="tophat", scarf_color=196, hat_color=238, phase=0),
    SnowmanSpec("Alto", center_x=20, base_y=14, height_offset=1, hat_type="beanie", scarf_color=34, hat_color=196, phase=2),
    SnowmanSpec("Tenor", center_x=39, base_y=14, height_offset=0, hat_type="earmuffs", scarf_color=39, hat_color=202, phase=1),
    SnowmanSpec("Soprano", center_x=51, base_y=14, height_offset=1, hat_type="santa", scarf_color=214, hat_color=196, phase=3),
]

# Deterministic snowflake tracks (x0, y0, speed_x, speed_y, char)
SNOWFLAKES = [
    (2, 0, 0, 1, "*"),
    (11, 2, 1, 1, "."),
    (17, 1, 0, 1, "*"),
    (24, 4, -1, 1, "."),
    (34, 0, 0, 1, "*"),
    (42, 3, 1, 1, "."),
    (48, 1, 0, 1, "*"),
    (56, 2, -1, 1, "."),
    (6, 5, 1, 1, "."),
    (14, 7, 0, 1, "*"),
    (26, 6, 0, 1, "."),
    (32, 8, -1, 1, "*"),
    (45, 5, 0, 1, "*"),
    (58, 6, -1, 1, "."),
    (1, 9, 1, 1, "."),
    (54, 10, 0, 1, "*"),
]

STARS = [
    (10, 0, "."),
    (18, 1, "+"),
    (22, 0, "."),
    (37, 0, "+"),
    (44, 1, "."),
    (53, 0, "*"),
    (57, 2, "."),
]


class Canvas:
    """Fixed-size 60x18 character and 256-color cell buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.cells: list[list[tuple[str, int, int]]] = [
            [(" ", FG_SNOW, BG_NIGHT) for _ in range(width)]
            for _ in range(height)
        ]

    def put(self, x: int, y: int, ch: str, fg: int, bg: int | None = None) -> None:
        """Place a single character at (x, y) if within bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and len(ch) == 1:
            cur_bg = self.cells[y][x][2] if bg is None else bg
            self.cells[y][x] = (ch, fg, cur_bg)

    def put_text(self, x: int, y: int, text: str, fg: int, bg: int | None = None) -> None:
        """Write a string starting at (x, y), skipping spaces if desired? No, writes all chars."""
        for i, ch in enumerate(text):
            self.put(x + i, y, ch, fg, bg)

    def set_bg(self, x: int, y: int, bg: int) -> None:
        """Update only the background color of cell (x, y)."""
        if 0 <= x < self.width and 0 <= y < self.height:
            ch, fg, _ = self.cells[y][x]
            self.cells[y][x] = (ch, fg, bg)

    def render(self) -> str:
        """Render the buffer to an ANSI-colored string with <= WIDTH cols and HEIGHT rows."""
        lines: list[str] = []
        for row in self.cells:
            parts: list[str] = []
            last_fg = -1
            last_bg = -1
            for ch, fg, bg in row:
                if fg != last_fg or bg != last_bg:
                    parts.append(f"\x1b[38;5;{fg};48;5;{bg}m")
                    last_fg = fg
                    last_bg = bg
                parts.append(ch)
            parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def _in_lamp_cone(x: int, y: int) -> bool:
    """Return True if (x, y) falls inside the streetlamp's warm light cone."""
    if y < 3 or y > 13:
        return False
    half_width = 2 + (y - 3) * 1.25
    return abs(x - 29) <= half_width


def _draw_sky_and_ground(canvas: Canvas, frame: int) -> None:
    """Draw the night sky, moon, stars, lamp light cone, and snowy ground."""
    # Warm light cone tint in the sky
    for y in range(3, 14):
        for x in range(WIDTH):
            if _in_lamp_cone(x, y):
                canvas.set_bg(x, y, BG_CONE)

    # Crescent moon in upper left
    canvas.put_text(3, 0, ".--", FG_MOON)
    canvas.put_text(2, 1, "(", FG_MOON)
    canvas.put_text(3, 2, "'--", FG_MOON)

    # Twinkling stars
    for idx, (sx, sy, ch) in enumerate(STARS):
        twinkle = (frame + idx) % 6
        fg = FG_STAR if twinkle < 4 else FG_SNOW_DIM
        canvas.put(sx, sy, ch, fg)

    # Snowy ground (rows 14..16)
    for y in range(14, 17):
        for x in range(WIDTH):
            bg = BG_SNOW_LIT if (y in (14, 15) and abs(x - 29) <= 13) else BG_SNOW
            canvas.put(x, y, " ", FG_GROUND_TEXT, bg)

    # Subtle snowdrift contours on row 15 and snow texture on row 16
    drift = "~  _.-^-._   ~     _.-^-._   ~   _.-^-._   ~   _.-^-._  ~"
    for i, ch in enumerate(drift[:WIDTH]):
        if ch != " ":
            bg = BG_SNOW_LIT if abs(i - 29) <= 13 else BG_SNOW
            fg = 179 if bg == BG_SNOW_LIT else FG_GROUND_TEXT
            canvas.put(i, 15, ch, fg, bg)

    sparkles = "  .       ~         .    *    .         ~       .        ."
    for i, ch in enumerate(sparkles[:WIDTH]):
        if ch != " ":
            canvas.put(i, 16, ch, FG_GROUND_TEXT, BG_SNOW)

    # Lyric banner on row 17
    carol_idx = (frame // 24) % len(CAROLS)
    lyric = f"♪ {CAROLS[carol_idx]} ♪"
    if len(lyric) > WIDTH - 2:
        lyric = lyric[: WIDTH - 2]
    start_x = max(0, (WIDTH - len(lyric)) // 2)
    canvas.put_text(start_x, 17, lyric, FG_LYRIC, BG_NIGHT)


def _draw_streetlamp(canvas: Canvas, frame: int) -> None:
    """Draw the central Victorian streetlamp with animated warm glow."""
    cx = 29
    # Lamp cap and lantern
    canvas.put_text(cx - 2, 1, "╭───╮", FG_LAMP_METAL)
    glow_char = "*" if (frame // 2) % 2 == 0 else "·"
    canvas.put(cx - 2, 2, "│", FG_LAMP_METAL)
    canvas.put(cx - 1, 2, glow_char, FG_LAMP_GLOW)
    canvas.put(cx, 2, "O", FG_LAMP_CORE)
    canvas.put(cx + 1, 2, glow_char, FG_LAMP_GLOW)
    canvas.put(cx + 2, 2, "│", FG_LAMP_METAL)
    canvas.put_text(cx - 2, 3, "╰─┬─╯", FG_LAMP_METAL)

    # Warm sparkles near the lantern
    if frame % 2 == 0:
        canvas.put(cx - 4, 2, ".", FG_LAMP_GLOW)
        canvas.put(cx + 4, 2, ".", FG_LAMP_GLOW)
    else:
        canvas.put(cx - 3, 3, "'", FG_LAMP_GLOW)
        canvas.put(cx + 3, 3, "'", FG_LAMP_GLOW)

    # Lamp post
    for y in range(4, 14):
        canvas.put(cx, y, "│", FG_LAMP_METAL)

    # Festive holly ribbon on the post (green leaves, red berry)
    canvas.put(cx - 1, 7, ">", 34)
    canvas.put(cx, 7, "o", 196)
    canvas.put(cx + 1, 7, "<", 34)

    # Lamp base on snowy ground
    canvas.put_text(cx - 2, 14, "__|__", FG_LAMP_METAL, BG_SNOW_LIT)


def _draw_hat(canvas: Canvas, cx: int, top_y: int, hat_type: str, hat_color: int) -> None:
    """Draw a snowman's hat above its head."""
    if hat_type == "tophat":
        canvas.put_text(cx - 2, top_y, " ___ ", hat_color)
        canvas.put_text(cx - 3, top_y + 1, "_|___|_", hat_color)
    elif hat_type == "beanie":
        canvas.put(cx, top_y, "*", FG_SNOW)
        canvas.put_text(cx - 2, top_y + 1, ".---.", hat_color)
    elif hat_type == "earmuffs":
        canvas.put_text(cx - 2, top_y + 1, ".---.", hat_color)
    elif hat_type == "santa":
        canvas.put(cx + 1, top_y, "*", FG_SNOW)
        canvas.put_text(cx - 2, top_y + 1, "/^^^\\", hat_color)


def _draw_snowman(canvas: Canvas, spec: SnowmanSpec, frame: int) -> None:
    """Draw one singing snowman with animated mouth, bobbing, and sheet music."""
    cx = spec.center_x
    # Gentle singing bob on the upper body while keeping the base planted on the snow
    bob = -1 if (frame + spec.phase) % 8 == 0 else 0
    base_y = spec.base_y
    top_y = 6 + spec.height_offset + bob

    # Hat (occupies top_y and top_y + 1)
    _draw_hat(canvas, cx, top_y, spec.hat_type, spec.hat_color)

    # Head (2 rows: eyes+nose, then singing mouth)
    head_y = top_y + 2
    if spec.hat_type == "earmuffs":
        canvas.put(cx - 4, head_y, "@", spec.hat_color)
        canvas.put(cx + 4, head_y, "@", spec.hat_color)

    # Eyes and carrot nose
    canvas.put(cx - 3, head_y, "(", FG_OUTLINE)
    canvas.put(cx - 1, head_y, "o", FG_EYE)
    canvas.put(cx, head_y, ">", FG_NOSE)
    canvas.put(cx + 1, head_y, "o", FG_EYE)
    canvas.put(cx + 3, head_y, ")", FG_OUTLINE)
    canvas.put(cx - 2, head_y, " ", FG_BODY)
    canvas.put(cx + 2, head_y, " ", FG_BODY)

    # Singing mouth cycles through open/mid/wide shapes
    mouths = ["o", "O", "o", "-"]
    mouth = mouths[(frame + spec.phase) % len(mouths)]
    canvas.put_text(cx - 3, head_y + 1, "(     )", FG_OUTLINE)
    canvas.put(cx, head_y + 1, mouth, FG_EYE)

    # Scarf & arms holding carol book
    scarf_y = head_y + 2
    canvas.put(cx - 3, scarf_y, "/", FG_LAMP_METAL)
    canvas.put_text(cx - 2, scarf_y, "#####", spec.scarf_color)
    canvas.put(cx + 3, scarf_y, "\\", FG_LAMP_METAL)
    canvas.put_text(cx + 4, scarf_y, "[♪]", FG_BOOK)

    # Torso (stretches cleanly down to planted base_y)
    torso_y = scarf_y + 1
    for y in range(torso_y, base_y):
        if y == torso_y:
            canvas.put_text(cx - 3, y, "(  :  )", FG_OUTLINE)
            canvas.put(cx, y, ":", FG_COAL)
        else:
            canvas.put_text(cx - 4, y, "(   :   )", FG_OUTLINE)
            canvas.put(cx, y, ":", FG_COAL)

    # Base resting on snow
    canvas.put_text(cx - 3, base_y, "-------", FG_OUTLINE, BG_SNOW_LIT if abs(cx - 29) <= 13 else BG_SNOW)


def _draw_notes(canvas: Canvas, frame: int) -> None:
    """Draw musical notes rising from the singing snowmen."""
    note_chars = ["♪", "♫", "♪", "♩"]
    note_colors = [FG_NOTE_1, FG_NOTE_2, FG_NOTE_3, FG_NOTE_1]
    for idx, spec in enumerate(SNOWMEN):
        # Each snowman emits 2 staggered rising notes
        for stream in range(2):
            step = (frame + spec.phase * 2 + stream * 3) % 7
            if step >= 5:
                continue
            y = 5 + spec.height_offset - step
            sway = -1 if (step % 2 == 0) else 1
            x = spec.center_x + (2 if stream == 0 else -2) + sway
            if y >= 0:
                ch = note_chars[(idx + stream) % len(note_chars)]
                fg = note_colors[(idx + stream) % len(note_colors)]
                canvas.put(x, y, ch, fg)


def _inside_snowman(x: int, y: int) -> bool:
    """Return True if (x, y) is inside any snowman's body area."""
    for spec in SNOWMEN:
        if y >= 7 + spec.height_offset and abs(x - spec.center_x) <= 4:
            return True
    return False


def _draw_snowfall(canvas: Canvas, frame: int) -> None:
    """Overlay gentle falling snow across the night sky."""
    for x0, y0, sx, sy, ch in SNOWFLAKES:
        x = (x0 + frame * sx) % WIDTH
        y = (y0 + frame * sy) % 14
        cur_ch, _, _ = canvas.cells[y][x]
        if cur_ch == " " and not _inside_snowman(x, y):
            fg = FG_LAMP_GLOW if _in_lamp_cone(x, y) else FG_SNOW
            canvas.put(x, y, ch, fg)


def render_frame(frame: int) -> str:
    """Build and render a single 60x18 animation frame."""
    canvas = Canvas(WIDTH, HEIGHT)
    _draw_sky_and_ground(canvas, frame)
    _draw_streetlamp(canvas, frame)
    for spec in SNOWMEN:
        _draw_snowman(canvas, spec, frame)
    _draw_notes(canvas, frame)
    _draw_snowfall(canvas, frame)
    return canvas.render()


def run_animation(fps: float = 4.0) -> int:
    """Run the continuous terminal animation until Ctrl+C."""
    stop = False

    def _handle_sig(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, _handle_sig)
    signal.signal(signal.SIGTERM, _handle_sig)

    delay = 1.0 / max(fps, 0.5)
    frame = 0
    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    try:
        while not stop:
            sys.stdout.write(HOME_CURSOR + render_frame(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="A choir of snowmen singing under a streetlamp."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    parser.add_argument(
        "--fps",
        type=float,
        default=4.0,
        help="Animation frames per second (default: 4.0).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point for the snowman choir terminal program."""
    args = parse_args(argv)
    if args.once:
        sys.stdout.write(render_frame(frame=8) + "\n")
        sys.stdout.flush()
        return 0
    return run_animation(fps=args.fps)


if __name__ == "__main__":
    raise SystemExit(main())
