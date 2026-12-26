"""A sack of toys that hops across the room.

The sack bounces left and right across a little wall-and-floor room, with
its toys peeking out of the top. Each hop is an arc, then a squash on
landing and a puff of dust. Press Ctrl+C to stop.

    python3 main.py          animate (Ctrl+C ends it)
    python3 main.py --once   print one picture and stop
"""
import argparse
import sys
import time

WIDTH, ROWS = 60, 18
GROUND = 15            # row where the sack's bottom sits on the floor
FLOOR = 16             # first floor row (a second floor row sits below it)
HOP_FRAMES = 8         # frames in the air
LAND_FRAMES = 4        # frames squashed on the floor between hops
PEAK = 5               # rows the sack rises at the top of a hop
STEP = 11              # columns travelled per hop
DELAY = 0.12           # seconds per frame
CYCLE = HOP_FRAMES + LAND_FRAMES
ONCE_FRAME = CYCLE + HOP_FRAMES // 2   # mid-air at the top of the second hop

RESET = "\x1b[0m"
HIDE, SHOW, CLEAR, HOME = "\x1b[?25l", "\x1b[?25h", "\x1b[2J", "\x1b[H"

# letter in the sprite art -> (glyph, 256-colour code)
GLYPHS = {
    "b": ("█", 130),   # sack cloth
    "h": ("▓", 180),   # light patch on the sack
    "n": ("▒", 94),    # neck, in the shadow of the tie
    "r": ("═", 196),   # red ribbon
    "e": ("●", 232),   # eyes
    "m": ("◡", 232),   # smile
    "Y": ("●", 226),   # yellow ball
    "G": ("■", 34),    # green block
    "B": ("◆", 33),    # blue diamond
    "R": ("▲", 196),   # red pyramid
}

# Sprite art, facing right. The first two rows are toys peeking out.
SACK_ART = [
    "  Y    G   B    ",
    "   R  Y    G  B ",
    "     nnrrnn     ",
    "    hbbbbbbb    ",
    "   hbbbbbbbbb   ",
    "  hbbbbbbbbbbb  ",
    "  hbeebbbbeebb  ",
    "  bbbbbmmbbbbb  ",
    "   bbbbbbbbbb   ",
    "    bbbbbbbb    ",
]
SPRITE_W = 16
SPAN = WIDTH - SPRITE_W  # furthest left column the sack can reach


def bounce(d):
    """Column for a distance travelled, bouncing between the two walls."""
    m = d % (2 * SPAN)
    return m if m <= SPAN else 2 * SPAN - m


def facing_left(d):
    """True while the sack is heading back towards the left wall."""
    return (d % (2 * SPAN)) > SPAN


def hop_height(t):
    """Rows above the floor, for t from 0 (take-off) to 1 (landing)."""
    return round(PEAK * 4 * t * (1 - t))


def hop_state(frame):
    """Return (distance, height, squashed, frames_since_landing) for a frame.

    frames_since_landing is None while the sack is in the air.
    """
    n, phase = divmod(frame, CYCLE)
    if phase < HOP_FRAMES:
        t = phase / HOP_FRAMES
        return n * STEP + STEP * t, hop_height(t), False, None
    return (n + 1) * STEP, 0, True, phase - HOP_FRAMES


def sprite_rows(squashed, left):
    """Rows of the sprite for this pose and direction."""
    rows = SACK_ART[1:] if squashed else SACK_ART
    if left:
        rows = [row[::-1] for row in rows]
    return rows


def blank():
    return [[(" ", None)] * WIDTH for _ in range(ROWS)]


def put(canvas, x, y, glyph, colour):
    if 0 <= x < WIDTH and 0 <= y < ROWS:
        canvas[y][x] = (glyph, colour)


def draw_room(canvas):
    # wallpaper: a quiet grid of dots
    for y in range(0, FLOOR, 4):
        for x in range(0, WIDTH, 10):
            put(canvas, x, y, "·", 237)
    # night window with stars and a cross bar
    x0, x1, y0, y1 = 46, 57, 1, 7
    mid_x, mid_y = (x0 + x1) // 2, (y0 + y1) // 2
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            if x in (x0, x1) and y in (y0, y1):
                glyph = "┌┐└┘"[(y == y1) * 2 + (x == x1)]
            elif x in (x0, x1):
                glyph = "│"
            elif y in (y0, y1):
                glyph = "─"
            elif x == mid_x or y == mid_y:
                glyph = "┼" if (x == mid_x and y == mid_y) else ("│" if x == mid_x else "─")
            else:
                glyph = "*" if (x * 5 + y) % 13 == 0 else "░"
            colour = 94 if glyph in "┌┐└┘│─┼" else (231 if glyph == "*" else 24)
            put(canvas, x, y, glyph, colour)
    # floor boards and shadowed skirting
    for x in range(WIDTH):
        put(canvas, x, FLOOR, "═", 94)
        put(canvas, x, FLOOR + 1, "░", 58)


def draw_trail(canvas, frame):
    """Faint dots where the sack was a few frames ago, while it is airborne."""
    for k in (4, 8):
        earlier = frame - k
        if earlier < 0:
            continue
        d, height, _, _ = hop_state(earlier)
        if height:
            x = round(bounce(d)) + SPRITE_W // 2
            put(canvas, x, GROUND - height, "·", 240)


def draw_shadow(canvas, frame):
    d, height, _, _ = hop_state(frame)
    if not height:
        return
    width = max(4, SPRITE_W - 2 * height)
    start = round(bounce(d)) + (SPRITE_W - width) // 2
    for x in range(start, start + width):
        put(canvas, x, FLOOR, "░", 236)


def draw_dust(canvas, frame):
    d, _, _, landed = hop_state(frame)
    if landed is None or landed >= 2:
        return
    x = round(bounce(d))
    for px in (x - 2, x + SPRITE_W + 1):
        put(canvas, px, GROUND, "·", 255)
    if landed == 0:
        for px in (x - 1, x + SPRITE_W):
            put(canvas, px, GROUND - 1, "·", 252)


def draw_sack(canvas, frame):
    d, height, squashed, _ = hop_state(frame)
    x = round(bounce(d))
    rows = sprite_rows(squashed, facing_left(d))
    top = GROUND - height - len(rows) + 1
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch != " ":
                glyph, colour = GLYPHS[ch]
                put(canvas, x + c, top + r, glyph, colour)


def scene(frame):
    """The room as a ROWS x WIDTH grid of (glyph, colour) cells."""
    canvas = blank()
    draw_room(canvas)
    draw_trail(canvas, frame)
    draw_shadow(canvas, frame)
    draw_sack(canvas, frame)
    draw_dust(canvas, frame)
    return canvas


def to_ansi(canvas):
    """Render a grid with 256-colour ANSI codes, one line per row."""
    lines = []
    for row in canvas:
        out, current = [], None
        for glyph, colour in row:
            if colour != current:
                out.append(RESET if colour is None else f"\x1b[38;5;{colour}m")
                current = colour
            out.append(glyph)
        out.append(RESET)
        lines.append("".join(out))
    return "\n".join(lines)


def to_text(canvas):
    """Render a grid as plain text, without colour."""
    return "\n".join("".join(glyph for glyph, _ in row) for row in canvas)


def animate(out, frames=None, sleep=time.sleep):
    """Draw frames until Ctrl+C (or for `frames` frames, if given)."""
    out.write(HIDE + CLEAR)
    frame = 0
    try:
        while frames is None or frame < frames:
            out.write(HOME + to_ansi(scene(frame)))
            out.flush()
            sleep(DELAY)
            frame += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write(RESET + SHOW + "\n")
        out.flush()


def main(argv=None):
    parser = argparse.ArgumentParser(description="A sack of toys that hops across the room.")
    parser.add_argument("--once", action="store_true", help="print one picture and stop")
    args = parser.parse_args(argv)
    if args.once:
        sys.stdout.write(to_ansi(scene(ONCE_FRAME)) + "\n")
        return 0
    animate(sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
