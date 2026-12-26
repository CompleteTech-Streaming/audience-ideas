#!/usr/bin/env python3
"""A little bell stall on a snowy evening."""
import argparse
import random
import sys
import time

RESET = '\x1b[0m'
COLORS = {
    'snow': '\x1b[97m', 'sky': '\x1b[94m', 'roof': '\x1b[31m',
    'wood': '\x1b[33m', 'bell': '\x1b[93m', 'green': '\x1b[32m',
}
WIDTH, HEIGHT = 59, 18


def frame(tick=0):
    """Return a complete, coloured frame, without cursor controls."""
    canvas = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        for offset, char in enumerate(text):
            if 0 <= x + offset < WIDTH and 0 <= y < HEIGHT:
                canvas[y][x + offset] = (char, color)

    # Seeded flakes make every frame repeatable and keep the picture stable.
    rng = random.Random(11)
    for _ in range(65):
        x, y = rng.randrange(WIDTH), rng.randrange(HEIGHT - 1)
        put((x + (tick + y) // 3) % WIDTH, (y + tick // 2) % 17,
            rng.choice(['.', '*', '·']), 'snow')

    put(20, 1, '✦  BELL STALL  ✦', 'bell')
    put(14, 3, '       /\\       /\\       ', 'roof')
    put(14, 4, '      /  \\_____/  \\      ', 'roof')
    put(14, 5, '     /______________\\     ', 'roof')
    put(14, 6, '    /_/_/_/_/_/_/_/_/\\    ', 'roof')
    put(14, 7, '    |  ~  ~  ~  ~  | |    ', 'green')
    put(14, 8, '    |              | |    ', 'wood')
    put(14, 9, '    |              | |    ', 'wood')
    put(14, 10, '    |              | |    ', 'wood')
    put(14, 11, '    |______________|/     ', 'wood')
    put(14, 12, '    |  o  o  o  o  |      ', 'bell')
    put(14, 13, '    |==============|      ', 'wood')
    put(14, 14, '    |   •  •  •    |      ', 'wood')
    put(14, 15, '    |______________|      ', 'wood')
    for x in (21, 26, 31):
        sway = (tick // 2) % 3 - 1
        put(x, 8, '|', 'bell')
        put(x + sway, 9, '/\\', 'bell')
        put(x + sway - 1, 10, '(__)', 'bell')
    put(5, 11, '♪', 'bell')
    put(42, 9, '♫', 'bell')
    put(43, 14, 'ding!', 'snow')
    put(0, 17, '❄' + '─' * 57 + '❄', 'snow')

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
        print(frame())
        return
    try:
        sys.stdout.write('\x1b[?25l')
        tick = 0
        while True:
            sys.stdout.write('\x1b[H' + frame(tick))
            sys.stdout.flush()
            tick += 1
            time.sleep(0.3)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
