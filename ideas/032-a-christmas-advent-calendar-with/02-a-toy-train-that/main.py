#!/usr/bin/env python3
"""A little train makes its way around a Christmas tree."""
import argparse
import math
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\033[0m"
COLORS = {
    "snow": "\033[97m", "tree": "\033[32m", "star": "\033[93m",
    "ornament": "\033[91m", "track": "\033[90m", "train": "\033[91m",
    "gold": "\033[93m", "trunk": "\033[33m", "sky": "\033[96m",
}


def frame(step=0):
    """Return a complete coloured frame; step advances the train on its loop."""
    canvas = [[(' ', 'snow') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        for i, char in enumerate(text):
            if 0 <= x + i < WIDTH and 0 <= y < HEIGHT and char != ' ':
                canvas[y][x + i] = (char, color)

    put(2, 0, '✦', 'sky')
    put(48, 1, '✧', 'sky')
    put(9, 4, '·', 'sky')
    put(53, 5, '✦', 'sky')
    put(21, 0, 'M E R R Y  &  B R I G H T', 'sky')
    put(29, 2, '★', 'star')
    for y, half in [(3, 1), (4, 2), (5, 3), (6, 4), (7, 5), (8, 6), (9, 7), (10, 8)]:
        put(29 - half, y, '/' + '^' * (2 * half - 1) + '\\', 'tree')
    for x, y in [(29, 4), (27, 6), (32, 6), (25, 8), (30, 8), (34, 9), (27, 10)]:
        put(x, y, '●', 'ornament' if (x + y) % 2 else 'gold')
    put(28, 11, '|||', 'trunk')
    put(25, 12, '[_|_]', 'trunk')

    # The rails form an oval; the train follows the same closed curve.
    for i in range(160):
        angle = 2 * math.pi * i / 160
        x = round(29 + 24 * math.cos(angle))
        y = round(13 + 3 * math.sin(angle))
        if canvas[y][x][0] == ' ':
            put(x, y, '·', 'track')
    angle = 2 * math.pi * (step % 80) / 80
    x = round(29 + 24 * math.cos(angle))
    y = round(13 + 3 * math.sin(angle))
    # Keep the little engine inside the canvas even at the edge of the oval.
    x = max(2, min(WIDTH - 7, x))
    put(x, y - 1, '▟██▙', 'train')
    put(x - 1, y, '◉══◉', 'gold')
    put(18, 17, 'A LITTLE CHRISTMAS EXPRESS', 'sky')

    lines = []
    for row in canvas:
        line, active = '', None
        for char, color in row:
            if color != active:
                line += COLORS[color]
                active = color
            line += char
        lines.append(line.rstrip() + RESET)
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args(argv)
    if args.once:
        print(frame(18))
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        step = 0
        while True:
            sys.stdout.write('\033[H' + frame(step))
            sys.stdout.flush()
            step += 1
            time.sleep(0.12)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
