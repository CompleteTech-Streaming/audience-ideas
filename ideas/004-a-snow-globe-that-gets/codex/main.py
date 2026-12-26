"""A tiny snow globe for a terminal."""
import math
import random
import sys
import time

WIDTH = 45
HEIGHT = 18
RESET = '\x1b[0m'
CYAN = '\x1b[96m'
WHITE = '\x1b[97m'
GREEN = '\x1b[92m'
GOLD = '\x1b[93m'
BLUE = '\x1b[94m'

# The opening inside the glass, indexed by screen row.
GLASS = {3: (17, 27), 4: (14, 30), 5: (12, 32), 6: (11, 33),
         7: (10, 34), 8: (10, 34), 9: (10, 34), 10: (11, 33),
         11: (12, 32), 12: (14, 30), 13: (17, 27)}


def new_snow(rng, count=36):
    """Scatter flakes inside the glass, with individual falling speeds."""
    flakes = []
    for _ in range(count):
        y = rng.uniform(3, 13)
        left, right = GLASS[round(y)]
        flakes.append([rng.uniform(left, right), y, rng.uniform(0.16, 0.24)])
    return flakes


def advance(flakes, tick, rng):
    """Every few seconds a shake lifts the snow; gravity settles it again."""
    phase = tick % 100
    if phase == 0:
        for flake in flakes:
            flake[1] = rng.uniform(3, 9)
            left, right = GLASS[round(flake[1])]
            flake[0] = rng.uniform(left, right)
    for flake in flakes:
        x, y, speed = flake
        if phase < 15:
            x += math.sin(tick * 1.3 + y) * 0.8
        y = min(13, y + speed * (1 if phase < 65 else 0.35))
        left, right = GLASS[round(y)]
        flake[0] = max(left, min(right, x))
        flake[1] = y


def render(flakes, shaking=False):
    """Compose a full, fixed-size frame with ANSI colour on visible ink."""
    canvas = [[(' ', RESET) for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        for i, char in enumerate(text):
            if 0 <= x + i < WIDTH and 0 <= y < HEIGHT:
                canvas[y][x + i] = (char, color)

    put(15, 0, '✦  SNOW GLOBE  ✦', GOLD)
    put(17, 2, '.-─────────-.', CYAN)
    for y, (left, right) in GLASS.items():
        put(left - 1, y, '╱' if y < 7 else ('╲' if y > 9 else '│'), CYAN)
        put(right + 1, y, '╲' if y < 7 else ('╱' if y > 9 else '│'), CYAN)
    for x, y, _ in flakes:
        row = max(3, min(13, round(y)))
        left, right = GLASS[row]
        col = max(left, min(right, round(x)))
        put(col, row, '·' if row == 13 else '❄', WHITE)
    put(20, 7, ' /▲' + chr(92), GREEN)
    put(19, 8, ' /▲▲\u005c', GREEN)
    put(18, 9, ' /▲▲▲▲\u005c', GREEN)
    put(18, 10, '/▲▲▲▲▲▲\u005c', GREEN)
    put(21, 11, '▐▌', GOLD)
    put(16, 12, '▁▁▁▁▁▁▁▁▁▁▁▁▁', WHITE)
    put(16, 14, '╰───────────╯', CYAN)
    put(15, 15, '╔═════════════════╗', BLUE)
    put(15, 16, '╚══ LET IT SNOW ══╝', GOLD)
    put(14, 17, '✧ shake! ✧' if shaking else '✧ softly settling ✧', CYAN)
    return '\n'.join(''.join(color + ch if ch != ' ' else ch for ch, color in row).rstrip() + RESET for row in canvas)


def main():
    rng = random.Random(25)
    flakes = new_snow(rng)
    if '--once' in sys.argv[1:]:
        print(render(flakes))
        return
    print('\x1b[?25l\x1b[2J', end='', flush=True)
    tick = 0
    try:
        while True:
            advance(flakes, tick, rng)
            print('\x1b[H' + render(flakes, tick % 100 < 15), end='', flush=True)
            tick += 1
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        print(RESET + '\x1b[?25h', flush=True)


if __name__ == '__main__':
    main()
