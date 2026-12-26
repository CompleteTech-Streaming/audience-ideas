"""A steam train crossing a bridge in a snowstorm."""

from __future__ import annotations

import argparse
import math
import random
import sys
import time

WIDTH = 60
HEIGHT = 18

# ANSI color codes (16/256-color safe for standard terminals)
RESET = "\x1b[0m"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"
CLEAR_SCREEN = "\x1b[2J\x1b[H"
HOME_CURSOR = "\x1b[H"

# Foreground colors (256-color palette for rich winter + warm train contrast)
C_SKY = "\x1b[38;5;24m"        # Deep winter blue
C_MOUNTAIN = "\x1b[38;5;60m"   # Muted slate-blue
C_PINE = "\x1b[38;5;22m"       # Dark evergreen
C_SNOW_BRIGHT = "\x1b[38;5;255m"
C_SNOW_MID = "\x1b[38;5;250m"
C_SNOW_DIM = "\x1b[38;5;244m"
C_BRIDGE = "\x1b[38;5;102m"    # Stone grey-taupe
C_BRIDGE_DARK = "\x1b[38;5;240m"
C_RAIL = "\x1b[38;5;248m"
C_RIVER = "\x1b[38;5;31m"      # Icy teal-blue
C_LOCO_BODY = "\x1b[38;5;238m" # Dark iron charcoal
C_LOCO_TRIM = "\x1b[38;5;160m" # Classic crimson trim
C_GOLD = "\x1b[38;5;220m"      # Warm headlight / brass
C_WINDOW = "\x1b[38;5;221m"    # Cozy amber window light
C_CARRIAGE = "\x1b[38;5;52m"   # Deep burgundy carriage
C_CARRIAGE_ROOF = "\x1b[38;5;253m"  # Snow-dusted roof
C_EMBER = "\x1b[38;5;208m"     # Warm furnace/stack glow
C_STEAM_BRIGHT = "\x1b[38;5;255m"
C_STEAM_MID = "\x1b[38;5;250m"
C_STEAM_DIM = "\x1b[38;5;243m"


class Canvas:
    """A 60x18 character and color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Place a single character with optional ANSI color if within bounds."""
        if 0 <= x < self.width and 0 <= y < self.height:
            self.chars[y][x] = ch
            self.colors[y][x] = color

    def draw_text(self, x: int, y: int, text: str, color: str = "", transparent: str = "") -> None:
        """Draw a string horizontally starting at (x, y)."""
        if not (0 <= y < self.height):
            return
        for idx, ch in enumerate(text):
            if transparent and ch == transparent:
                continue
            self.put(x + idx, y, ch, color)

    def render(self) -> str:
        """Render the buffer into ANSI-colored lines."""
        lines: list[str] = []
        for y in range(self.height):
            row_chars = self.chars[y]
            row_colors = self.colors[y]
            parts: list[str] = []
            current_color = ""
            for x in range(self.width):
                col = row_colors[x]
                if col != current_color:
                    if current_color:
                        parts.append(RESET)
                    if col:
                        parts.append(col)
                    current_color = col
                parts.append(row_chars[x])
            if current_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def _generate_snowflakes(count: int = 75, seed: int = 42) -> list[tuple[float, float, float, float, str, str]]:
    """Create deterministic snowflake particles: (x0, y0, vx, vy, char, color)."""
    rng = random.Random(seed)
    flakes = []
    glyphs = [
        ("*", C_SNOW_BRIGHT, 1.3),
        ("❄", C_SNOW_BRIGHT, 1.2),
        ("·", C_SNOW_MID, 0.9),
        ("•", C_SNOW_MID, 1.0),
        (".", C_SNOW_DIM, 0.7),
        ("'", C_SNOW_DIM, 0.8),
    ]
    for _ in range(count):
        x0 = rng.uniform(0, WIDTH)
        y0 = rng.uniform(0, HEIGHT)
        glyph, color, speed = rng.choice(glyphs)
        vx = -rng.uniform(0.9, 1.7) * speed  # Wind blowing right-to-left
        vy = rng.uniform(0.35, 0.75) * speed
        flakes.append((x0, y0, vx, vy, glyph, color))
    return flakes


SNOWFLAKES = _generate_snowflakes()


def _draw_backdrop(canvas: Canvas) -> None:
    """Draw distant mountains, pine trees on cliff banks, and the snowy gorge."""
    # Distant mountain ridges
    mountains = [
        (0, 6, "  /\\    /\\"),
        (0, 7, " /  \\  /  \\"),
        (0, 8, "/    \\/    \\"),
        (46, 6, "  /\\     /\\"),
        (46, 7, " /  \\   /  \\"),
        (46, 8, "/    \\ /    \\"),
    ]
    for x, y, text in mountains:
        canvas.draw_text(x, y, text, C_MOUNTAIN, transparent=" ")

    # Snow caps on mountain peaks
    canvas.draw_text(2, 6, "/\\", C_SNOW_MID)
    canvas.draw_text(8, 6, "/\\", C_SNOW_MID)
    canvas.draw_text(48, 6, "/\\", C_SNOW_MID)
    canvas.draw_text(55, 6, "/\\", C_SNOW_MID)

    # Pine trees on left and right gorge cliffs (rows 8-10)
    left_pines = [
        (1, 8, "^   ^"),
        (0, 9, "/|\\ /|\\"),
        (0, 10, "/_\\ /_\\"),
    ]
    right_pines = [
        (53, 8, "^   ^"),
        (52, 9, "/|\\ /|\\"),
        (52, 10, "/_\\ /_\\"),
    ]
    for x, y, text in left_pines + right_pines:
        canvas.draw_text(x, y, text, C_PINE, transparent=" ")


def _draw_bridge(canvas: Canvas, train_center_x: float) -> None:
    """Draw the stone viaduct bridge, snow-covered rails, and icy river below."""
    # Row 11: Railway track & snow-dusted deck
    canvas.draw_text(0, 11, "═" * WIDTH, C_RAIL)
    for x in range(0, WIDTH, 4):
        canvas.put(x, 11, "╧", C_BRIDGE)

    # Row 12: Bridge parapet & top masonry
    canvas.draw_text(0, 12, "▀" * WIDTH, C_SNOW_MID)
    for x in range(0, WIDTH, 3):
        canvas.put(x, 12, "▓", C_BRIDGE)

    # Rows 13-16: Stone arches across the gorge
    # Three arches spanning x=7..21, x=23..37, x=39..53
    arch_spans = [(8, 20), (24, 36), (40, 52)]
    for y in range(13, 17):
        # Cliff banks on far left and far right
        left_bank = "▓▓▓▓▓▓▓" if y < 16 else "▓▓▓▓▓▓▓▓"
        right_bank = "▓▓▓▓▓▓▓" if y < 16 else "▓▓▓▓▓▓▓▓"
        canvas.draw_text(0, y, left_bank, C_BRIDGE_DARK)
        canvas.draw_text(WIDTH - len(right_bank), y, right_bank, C_BRIDGE_DARK)

        # Bridge piers
        for px in (7, 21, 22, 23, 37, 38, 39, 53):
            canvas.put(px, y, "█", C_BRIDGE)

    # Carve arch tops and inner sides
    for start, end in arch_spans:
        span_w = end - start + 1
        canvas.draw_text(start, 13, "╭" + "─" * (span_w - 2) + "╮", C_BRIDGE)
        canvas.put(start, 14, "│", C_BRIDGE_DARK)
        canvas.put(end, 14, "│", C_BRIDGE_DARK)
        canvas.put(start, 15, "│", C_BRIDGE_DARK)
        canvas.put(end, 15, "│", C_BRIDGE_DARK)

    # Row 17: Icy river & snowbanks with subtle warm reflection under the train
    for x in range(WIDTH):
        if x < 9 or x >= 51:
            canvas.put(x, 17, "▄", C_SNOW_MID)
        else:
            dist = abs(x - train_center_x)
            if dist < 10 and (x % 3 != 0):
                canvas.put(x, 17, "~", C_WINDOW)
            elif x % 4 == 0:
                canvas.put(x, 17, "≈", C_SNOW_DIM)
            else:
                canvas.put(x, 17, "~", C_RIVER)


def _draw_steam(canvas: Canvas, stack_x: int, stack_y: int, frame: int) -> None:
    """Draw billowing steam rising from the smokestack and blowing left in the wind."""
    # 14 steam puffs trailing up and to the left
    for i in range(14):
        age = (i + (frame % 3) * 0.35)
        px = int(round(stack_x - age * 1.45 - math.sin(frame * 0.25 + i) * 0.6))
        py = int(round(stack_y - 1 - age * 0.42))
        if py < 0 or px < 0 or px >= WIDTH:
            continue
        if i < 2:
            ch, col = ("@", C_STEAM_BRIGHT) if (frame + i) % 2 == 0 else ("O", C_STEAM_BRIGHT)
        elif i < 5:
            ch, col = ("O", C_STEAM_BRIGHT) if i % 2 == 0 else ("o", C_STEAM_MID)
        elif i < 9:
            ch, col = ("o", C_STEAM_MID) if i % 2 == 0 else ("~", C_STEAM_DIM)
        else:
            ch, col = (".", C_STEAM_DIM)
        canvas.put(px, py, ch, col)
        if 2 <= i <= 7 and py - 1 >= 0:
            canvas.put(px - 1, py - 1, "o" if i < 5 else ".", C_STEAM_DIM)


def _draw_headlight(canvas: Canvas, front_x: int, y: int, frame: int) -> None:
    """Draw a warm headlight cone cutting through the snowstorm ahead of the train."""
    beam_len = 8
    for dx in range(1, beam_len + 1):
        bx = front_x + dx
        if bx >= WIDTH:
            break
        if dx <= 2:
            canvas.put(bx, y, "=", C_GOLD)
        elif dx <= 5:
            canvas.put(bx, y, "-", C_GOLD)
            if (dx + frame) % 2 == 0:
                canvas.put(bx, y - 1, "·", C_WINDOW)
            else:
                canvas.put(bx, y + 1, "·", C_WINDOW)
        else:
            canvas.put(bx, y, "·", C_SNOW_DIM)


def _draw_train(canvas: Canvas, loco_front_x: int, frame: int) -> None:
    """Draw the steam locomotive, coal tender, and two warm-lit passenger carriages."""
    # Train layout from right (front) to left (back), total length = 37 chars
    # Locomotive: 14 chars wide (x = loco_front_x - 13 .. loco_front_x)
    # Tender: 7 chars wide
    # Carriage 1: 8 chars wide
    # Carriage 2: 8 chars wide
    wheel_spin = "O" if frame % 2 == 0 else "o"
    wheel_alt = "o" if frame % 2 == 0 else "O"

    # --- Locomotive (14 chars, front at loco_front_x) ---
    lx = loco_front_x - 13
    # Row 6: Cab roof & smokestack top
    canvas.draw_text(lx, 6, "▄██▄", C_CARRIAGE_ROOF)
    canvas.draw_text(lx + 9, 6, "▄█", C_LOCO_BODY)
    # Row 7: Cab window + boiler top + smokestack
    canvas.draw_text(lx, 7, "█", C_LOCO_BODY)
    canvas.draw_text(lx + 1, 7, "▓", C_WINDOW)
    canvas.draw_text(lx + 2, 7, "█", C_LOCO_BODY)
    canvas.draw_text(lx + 3, 7, "▄▄▄▄▄▄", C_LOCO_BODY)
    canvas.draw_text(lx + 9, 7, "██", C_LOCO_BODY)
    canvas.draw_text(lx + 11, 7, "▄", C_LOCO_TRIM)
    # Row 8: Boiler body & brass dome & headlight
    canvas.draw_text(lx, 8, "████", C_LOCO_BODY)
    canvas.draw_text(lx + 4, 8, "██████", C_LOCO_BODY)
    canvas.draw_text(lx + 6, 8, "▄", C_GOLD)
    canvas.draw_text(lx + 10, 8, "██", C_LOCO_TRIM)
    canvas.draw_text(lx + 12, 8, "▶", C_GOLD)
    # Row 9: Running board & cowcatcher
    canvas.draw_text(lx, 9, "▀▀▀▀▀▀▀▀▀▀▀▀", C_LOCO_TRIM)
    canvas.draw_text(lx + 12, 9, "▀\\", C_LOCO_TRIM)
    # Row 10: Driving wheels & cowcatcher base (14 chars total)
    canvas.draw_text(lx, 10, f" {wheel_spin}─{wheel_alt}  {wheel_spin}─{wheel_alt} ", C_LOCO_TRIM)
    canvas.draw_text(lx + 10, 10, " o /", C_LOCO_TRIM)

    # Ember glow at smokestack rim
    if frame % 2 == 0:
        canvas.put(lx + 10, 6, "▓", C_EMBER)

    # Steam from smokestack at (lx + 10, 6)
    _draw_steam(canvas, lx + 10, 6, frame)
    # Headlight beam
    _draw_headlight(canvas, loco_front_x, 8, frame)

    # --- Coal Tender (7 chars, lx - 7 .. lx - 1) ---
    tx = lx - 7
    canvas.draw_text(tx, 7, " ▄▄▄▄ ", C_BRIDGE_DARK)
    canvas.draw_text(tx, 8, "██████-", C_LOCO_BODY)
    canvas.draw_text(tx, 9, "▀▀▀▀▀▀ ", C_LOCO_TRIM)
    canvas.draw_text(tx, 10, f" {wheel_alt}  {wheel_spin} ", C_LOCO_TRIM)

    # --- Two Passenger Carriages (each 9 chars with coupler) ---
    for idx in range(2):
        cx = tx - 10 * (idx + 1)
        canvas.draw_text(cx, 7, " ▄▄▄▄▄▄▄ ", C_CARRIAGE_ROOF)
        canvas.draw_text(cx, 8, "█", C_CARRIAGE)
        canvas.draw_text(cx + 1, 8, "▓", C_WINDOW)
        canvas.draw_text(cx + 2, 8, "█", C_CARRIAGE)
        canvas.draw_text(cx + 3, 8, "▓", C_WINDOW)
        canvas.draw_text(cx + 4, 8, "█", C_CARRIAGE)
        canvas.draw_text(cx + 5, 8, "▓", C_WINDOW)
        canvas.draw_text(cx + 6, 8, "█", C_CARRIAGE)
        canvas.draw_text(cx + 7, 8, "▓", C_WINDOW)
        canvas.draw_text(cx + 8, 8, "█-", C_CARRIAGE)
        canvas.draw_text(cx, 9, "▀▀▀▀▀▀▀▀▀", C_CARRIAGE)
        canvas.draw_text(cx, 10, f" {wheel_spin}     {wheel_alt} ", C_LOCO_TRIM)


def _draw_snowstorm(canvas: Canvas, frame: int) -> None:
    """Overlay animated wind-driven snow across the scene."""
    for x0, y0, vx, vy, glyph, color in SNOWFLAKES:
        x = int((x0 + vx * frame) % WIDTH)
        y = int((y0 + vy * frame) % HEIGHT)
        # Keep train bodies and windows readable; let snow drift in front sparsely over open areas
        existing = canvas.chars[y][x]
        if existing in (" ", "~", "≈", "·") or (
            existing in ("═", "╧", "│", "─") and (x * 31 + y * 17 + frame) % 5 == 0
        ):
            canvas.put(x, y, glyph, color)

    # Occasional wind gusts in the sky
    gust_y = (frame // 3) % 5 + 1
    gust_x = (WIDTH - (frame * 3) % (WIDTH + 10))
    canvas.draw_text(gust_x, gust_y, "~≈~", C_SNOW_DIM, transparent=" ")


def render_frame(frame: int) -> str:
    """Build and render a single 60x18 frame for the given animation step."""
    canvas = Canvas(WIDTH, HEIGHT)
    # Train cycles smoothly across the screen from left (-10) to right (WIDTH + 40)
    cycle_len = WIDTH + 52
    loco_front_x = ((frame % cycle_len) - 10)
    train_center_x = loco_front_x - 16.0

    _draw_backdrop(canvas)
    _draw_bridge(canvas, train_center_x)
    _draw_train(canvas, loco_front_x, frame)
    _draw_snowstorm(canvas, frame)
    return canvas.render()


def run_once(frame: int = 49) -> None:
    """Print one finished color frame and exit."""
    print(render_frame(frame))


def run_animation(fps: float = 10.0) -> None:
    """Run the terminal animation until interrupted by Ctrl+C."""
    delay = 1.0 / fps
    frame = 36  # Start with the train already entering the bridge
    sys.stdout.write(HIDE_CURSOR + CLEAR_SCREEN)
    sys.stdout.flush()
    try:
        while True:
            output = render_frame(frame)
            sys.stdout.write(HOME_CURSOR + output)
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="A steam train crossing a bridge in a snowstorm."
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
