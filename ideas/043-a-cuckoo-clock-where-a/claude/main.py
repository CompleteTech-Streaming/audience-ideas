"""A cuckoo clock where a tiny reindeer pops out every hour."""
import math
import sys
import time

WIDTH, HEIGHT = 60, 18
HOUSE_X = 15                    # the clock's left edge, in columns
FACE_X, FACE_Y = 15, 8          # clock face centre, relative to the clock
LEDGE_ROW = 15                  # the reindeer hides behind this shelf
STRIKE_SECONDS = 4.0            # one cuckoo call lasts this long
FPS = 12
FAST_SPEED = 360.0              # --fast: one clock hour every 10 seconds

RESET = "\x1b[0m"
HIDE_CURSOR, SHOW_CURSOR = "\x1b[?25l", "\x1b[?25h"
CLEAR, HOME = "\x1b[2J", "\x1b[H"

ROOF = (122, 60, 38)
SNOW = (248, 250, 255)
EAVE = (84, 40, 24)
WALL_A, WALL_B = (216, 172, 118), (198, 152, 100)
FRAME = (98, 56, 30)
FACE = (246, 240, 222)
RIM = (214, 172, 84)
HAND = (58, 34, 20)
CENTRE = (226, 60, 50)
DOOR = (60, 30, 18)
GOLD = (236, 190, 80)
LEDGE, LEDGE_DARK = (112, 66, 36), (70, 40, 22)
FLAKE, FLAKE_DIM = (206, 224, 255), (120, 150, 200)
TEXT = (250, 238, 206)
CALL = (255, 216, 96)

# A reindeer head with antlers. '.' is see-through.
REINDEER = (
    "a.a.....a.a",
    "aaa.....aaa",
    "..aaaaaaa..",
    "...hhhhh...",
    "..hehhehh..",
    "...hhnhh...",
    "...wwwww...",
)
REINDEER_COLOURS = {
    "a": (84, 50, 26), "h": (150, 92, 50), "e": (20, 14, 12),
    "n": (236, 52, 48), "w": (250, 226, 186),
}


REINDEER_CHARS = {"a": "\u2580", "h": "\u2593", "e": "\u2588", "n": "\u2588", "w": "\u2592"}

def noise(*values):
    """A repeatable pseudo-random number from 0 up to 1."""
    seed = 2166136261
    for value in values:
        seed = ((seed ^ int(value)) * 16777619) & 0xFFFFFFFF
        seed ^= seed >> 15
        seed = (seed * 2246822519) & 0xFFFFFFFF
        seed ^= seed >> 13
    return seed / 2 ** 32


def blank():
    return [[(" ", None)] * WIDTH for _ in range(HEIGHT)]


def put(grid, x, y, char, colour):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        grid[y][x] = (char, colour)


def build_clock():
    """The static parts of the clock, as {(x, y): (char, colour)} relative to HOUSE_X."""
    cells = {}

    def add(x, y, char, colour):
        cells[(x, y)] = (char, colour)

    # Roof: a snowy cap over two rows, then tiles.
    for y, inner in enumerate((4, 8, 12, 16, 20)):
        left = (30 - inner - 2) // 2
        add(left, y, "/", ROOF)
        add(left + inner + 1, y, "\\", ROOF)
        for x in range(left + 1, left + inner + 1):
            add(x, y, "\u2580" if y < 2 else "#", SNOW if y < 2 else ROOF)
    # Eaves, walls and frame.
    for x in range(30):
        add(x, 5, "\u2501", EAVE)
    for y in range(6, 15):
        for x in range(30):
            if x in (0, 29):
                add(x, y, "\u2502", FRAME)
            else:
                add(x, y, "\u2588", WALL_A if (x // 5) % 2 == 0 else WALL_B)
    # Clock face: a white oval with a gold rim.
    for dy in range(-2, 3):
        for dx in range(-4, 5):
            norm = (dx / 4) ** 2 + (dy / 2) ** 2
            if norm <= 1.05:
                if norm > 0.7:
                    add(FACE_X + dx, FACE_Y + dy, "\u2593", RIM)
                else:
                    add(FACE_X + dx, FACE_Y + dy, "\u2588", FACE)
    # Door: a gold frame around a dark opening, where the reindeer appears.
    add(12, 11, "\u256d", GOLD)
    add(18, 11, "\u256e", GOLD)
    for x in range(13, 18):
        add(x, 11, "\u2500", GOLD)
    for y in range(12, 15):
        add(12, y, "\u2502", GOLD)
        add(18, y, "\u2502", GOLD)
        for x in range(13, 18):
            add(x, y, "\u2588", DOOR)
    # Ledge and its shadow.
    for x in range(-2, 32):
        add(x, LEDGE_ROW, "\u2580", LEDGE)
        add(x, LEDGE_ROW + 1, "\u2588", LEDGE_DARK)
    return cells


CLOCK = build_clock()


def draw_snow(grid, t):
    for i in range(18):
        x = int(noise(i, 1) * WIDTH + math.sin(t * 0.7 + i) * 1.5) % WIDTH
        y = int(noise(i, 2) * HEIGHT + t * (0.4 + noise(i, 3) * 0.6)) % HEIGHT
        put(grid, x, y, "*" if i % 3 == 0 else ".", FLAKE if i % 2 else FLAKE_DIM)


def draw_hand(grid, angle, length, char, colour):
    for step in range(1, int(length * 4) + 1):
        s = step / 4
        x = FACE_X + round(math.sin(angle) * s * 2)
        y = FACE_Y - round(math.cos(angle) * s)
        put(grid, HOUSE_X + x, y, char, colour)


def draw_reindeer(grid, pop):
    """The reindeer rises from behind the ledge as pop goes from 0 to 1."""
    if pop <= 0:
        return
    top = round(LEDGE_ROW - 7 * pop)
    left = HOUSE_X + 15 - 5
    for row, line in enumerate(REINDEER):
        y = top + row
        if y >= LEDGE_ROW:
            continue
        for col, key in enumerate(line):
            if key != ".":
                put(grid, left + col, y, REINDEER_CHARS[key], REINDEER_COLOURS[key])


def pop_amount(elapsed):
    """How far out the reindeer is, from 0 (hidden) to 1 (fully out), after elapsed seconds."""
    if elapsed is None or not 0 <= elapsed < STRIKE_SECONDS:
        return 0.0
    up, hold_until = 1.2, 2.8
    if elapsed < up:
        return ease(elapsed / up)
    if elapsed < hold_until:
        return 1.0
    return ease(1 - (elapsed - hold_until) / (STRIKE_SECONDS - hold_until))


def ease(x):
    x = max(0.0, min(1.0, x))
    return 0.5 - 0.5 * math.cos(math.pi * x)


def calls_for(hour):
    """How many cuckoo calls a clock strikes at this hour (12 at midnight and noon)."""
    return hour % 12 or 12


def render(hour, minute, second, pop=0.0, coos=0, snow_t=0.0):
    """One frame as a WIDTH by HEIGHT grid of (char, colour) cells."""
    grid = blank()
    draw_snow(grid, snow_t)
    for (x, y), (char, colour) in CLOCK.items():
        put(grid, HOUSE_X + x, y, char, colour)
    draw_hand(grid, math.tau * ((hour % 12) + minute / 60) / 12, 1.5, "#", HAND)
    draw_hand(grid, math.tau * (minute + second / 60) / 60, 2.4, "#", HAND)
    put(grid, HOUSE_X + FACE_X, FACE_Y, "o", CENTRE)
    draw_reindeer(grid, pop)
    if coos:
        for x, char in enumerate(f"COO! x{coos}"):
            put(grid, 1 + x, 1, char, CALL)
    for x, char in enumerate(f"{hour:02d}:{minute:02d}:{second:02d}"):
        put(grid, 26 + x, HEIGHT - 1, char, TEXT)
    return grid


def to_ansi(grid):
    """Each row as a string of 24-bit colour codes."""
    lines = []
    for row in grid:
        parts, current = [], None
        for char, colour in row:
            if colour != current:
                if colour is None:
                    parts.append(RESET)
                else:
                    parts.append(f"\x1b[38;2;{colour[0]};{colour[1]};{colour[2]}m")
                current = colour
            parts.append(char)
        if current is not None:
            parts.append(RESET)
        lines.append("".join(parts))
    return lines


class Cuckoo:
    """Keeps the clock running, and starts a strike whenever the hour changes."""

    def __init__(self, now, speed=1.0):
        local = time.localtime(now)
        self.start = now
        self.speed = speed
        self.origin = local.tm_hour * 3600 + local.tm_min * 60 + local.tm_sec + (now % 1)
        self.last_hour = None
        self.strike_at = None
        self.strike_hour = None

    def frame(self, now):
        sim = (self.origin + (now - self.start) * self.speed) % 86400
        hour = int(sim // 3600)
        if self.last_hour is not None and hour != self.last_hour:
            self.strike_at = now
            self.strike_hour = hour
        self.last_hour = hour

        elapsed = None if self.strike_at is None else now - self.strike_at
        coos = 0
        if elapsed is not None and 0 <= elapsed < STRIKE_SECONDS:
            count = calls_for(self.strike_hour)
            coos = min(count, 1 + int(elapsed / STRIKE_SECONDS * count))
        return render(hour, int(sim % 3600 // 60), int(sim % 60),
                      pop=pop_amount(elapsed), coos=coos, snow_t=now)


def run_animation(fast=False, out=None, now=time.time, sleep=time.sleep):
    """Animate until Ctrl+C. Returns 0."""
    out = out or sys.stdout
    clock = Cuckoo(now(), FAST_SPEED if fast else 1.0)
    out.write(HIDE_CURSOR + CLEAR)
    try:
        while True:
            lines = to_ansi(clock.frame(now()))
            out.write(HOME + "\n".join(lines))
            out.flush()
            sleep(1 / FPS)
    except KeyboardInterrupt:
        pass
    finally:
        out.write(RESET + SHOW_CURSOR + CLEAR + HOME)
        out.flush()
    return 0


def print_picture(out=None):
    """One finished picture: the reindeer is out, at the current time."""
    out = out or sys.stdout
    local = time.localtime()
    grid = render(local.tm_hour, local.tm_min, local.tm_sec, pop=1.0,
                  coos=calls_for(local.tm_hour), snow_t=0.0)
    out.write("\n".join(to_ansi(grid)) + "\n")
    out.flush()
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--once" in argv:
        return print_picture()
    return run_animation(fast="--fast" in argv)


if __name__ == "__main__":
    sys.exit(main())
