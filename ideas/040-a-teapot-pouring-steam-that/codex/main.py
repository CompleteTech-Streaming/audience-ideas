#!/usr/bin/env python3
"""A little winter magic, drawn entirely in the terminal."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = '\x1b[0m'
COLORS = {'ink': '\x1b[38;5;117m', 'snow': '\x1b[38;5;195m',
          'steam': '\x1b[38;5;252m', 'pot': '\x1b[38;5;215m',
          'gold': '\x1b[38;5;221m', 'dim': '\x1b[38;5;103m'}


def frame(tick=0):
    """Return a complete colored frame, with no cursor control sequences."""
    grid = [[(' ', 'ink') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH:
                    grid[y][x + i] = (char, color)

    put(2, 0, 'A LITTLE WINTER MAGIC', 'gold')
    put(2, 1, '─────────────────────', 'dim')
    # The spout pours a curling ribbon upwards, where it becomes snow.
    steam = [(33, 10, '  ~'), (36, 9, ' ~'), (38, 8, '~'),
             (40, 7, ' ~'), (41, 6, '~'), (43, 5, ' ~')]
    for x, y, s in steam:
        put(x + (tick % 2), y, s, 'steam')
    flakes = [(45, 4, '✳'), (50, 2, '❄'), (54, 5, '✻'),
              (48, 7, '✧'), (56, 9, '❄'), (52, 11, '✳')]
    for i, (x, y, symbol) in enumerate(flakes):
        put(x, y + ((tick + i) % 3 == 2), symbol, 'snow')
    put(20, 7, '  .-.-.', 'gold')
    put(20, 8, '  `-+-\'', 'gold')
    put(14, 9, '   .-~~~~~~~~-.__', 'pot')
    put(14, 10, '  /              `--.__', 'pot')
    put(14, 11, ' (    ✦          __.--\' ', 'pot')
    put(14, 12, '  \\            /', 'pot')
    put(14, 13, '   `-._______.-\'', 'pot')
    put(10, 10, ' .-(', 'pot')
    put(9, 11, '(   )', 'pot')
    put(10, 12, ' `-\'', 'pot')
    put(5, 15, '❄  ·  ❅  ·  ❄  ·  ❅  ·  ❄  ·  ❅  ·  ❄  ·  ❅', 'snow')
    put(16, 17, 'steeped in snow & wonder', 'dim')
    lines = []
    for row in grid:
        line, current = '', None
        # Omit trailing spaces to keep redirected output tidy.
        while row and row[-1][0] == ' ':
            row.pop()
        for char, color in row:
            if color != current:
                line += COLORS[color]
                current = color
            line += char
        lines.append(line + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description='Watch a teapot make winter.')
    parser.add_argument('--once', action='store_true', help='print one picture and exit')
    args = parser.parse_args()
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write('\x1b[?25l\x1b[2J')
        tick = 0
        while True:
            sys.stdout.write('\x1b[H' + frame(tick) + '\x1b[J')
            sys.stdout.flush()
            tick += 1
            time.sleep(0.35)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
