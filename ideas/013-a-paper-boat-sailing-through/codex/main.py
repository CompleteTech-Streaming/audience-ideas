#!/usr/bin/env python3
"""A small paper boat beneath a shower of stars."""
import argparse
import random
import sys
import time

WIDTH, HEIGHT = 58, 18
RESET = "\x1b[0m"
COLORS = {
    "sky": "\x1b[38;5;110m",
    "star": "\x1b[38;5;229m",
    "trail": "\x1b[38;5;110m",
    "boat": "\x1b[38;5;230m",
    "fold": "\x1b[38;5;180m",
    "water": "\x1b[38;5;67m",
    "foam": "\x1b[38;5;117m",
    "title": "\x1b[38;5;152m",
}


def frame(tick=0):
    """Return a complete, coloured frame with fixed visible dimensions."""
    canvas = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for offset, char in enumerate(text):
                if 0 <= x + offset < WIDTH:
                    canvas[y][x + offset] = (char, color)

    # Fixed seeds keep the sky stable while the shooting stars drift downwards.
    rng = random.Random(13)
    for _ in range(38):
        x, y = rng.randrange(WIDTH), rng.randrange(1, 12)
        put(x, y, rng.choice(('·', '·', '.', '✦')), 'sky')
    for x, start, speed in ((5, 0, 1), (17, 4, 2), (29, 1, 1),
                            (42, 5, 2), (53, 2, 1)):
        y = (start + tick * speed) % 13
        if y > 0:
            put(x + 1, y - 1, '╱', 'trail')
        put(x, y, '✦', 'star')

    put(2, 0, 'a little voyage', 'title')
    put(47, 1, '☾', 'star')
    # Each line of the folded paper is independently coloured.
    boat_x = 22 + (tick // 5) % 3 - 1
    boat_y = 9 + (tick // 4) % 2
    put(boat_x + 9, boat_y, '╱╲', 'boat')
    put(boat_x + 8, boat_y + 1, '╱  ╲', 'boat')
    put(boat_x + 7, boat_y + 2, '╱ ╱╲ ╲', 'boat')
    put(boat_x + 2, boat_y + 3, '╲___╱____╲___╱', 'boat')
    put(boat_x + 3, boat_y + 4, '╲__________╱', 'fold')
    for y in range(15, 17):
        for x in range((y * 7 + tick) % 12 - 12, WIDTH, 12):
            put(x, y, '  ~~~~  ', 'water')
    put(boat_x, 15, '  ·  ~  ·  ~  ·', 'foam')
    put(18, 17, 'sailing on starlight', 'title')

    lines = []
    for row in canvas:
        pieces, current = [], None
        for char, color in row:
            if color != current:
                pieces.append(COLORS[color])
                current = color
            pieces.append(char)
        lines.append(''.join(pieces) + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write('\x1b[?25l\x1b[2J')
        tick = 0
        while True:
            sys.stdout.write('\x1b[H' + frame(tick) + '\n')
            sys.stdout.flush()
            tick += 1
            time.sleep(0.18)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
