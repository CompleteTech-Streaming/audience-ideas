#!/usr/bin/env python3
"""A little chairlift ride, drawn with ANSI terminal colours."""
import argparse
import sys
import time

WIDTH, HEIGHT = 59, 18
RESET = '\x1b[0m'
COLORS = {'sky': '\x1b[38;5;110m', 'snow': '\x1b[38;5;255m',
          'ridge': '\x1b[38;5;67m', 'cable': '\x1b[38;5;250m',
          'penguin': '\x1b[38;5;235m', 'beak': '\x1b[38;5;214m',
          'chair': '\x1b[38;5;203m', 'star': '\x1b[38;5;229m'}


def frame(tick=0):
    """Return a complete 59 x 18 picture; tick advances the lift uphill."""
    cells = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        for i, char in enumerate(text):
            if 0 <= x + i < WIDTH and 0 <= y < HEIGHT:
                cells[y][x + i] = (char, color)

    put(2, 0, 'P E N G U I N   P E A K   E X P R E S S', 'snow')
    for x, y in [(4, 3), (15, 2), (30, 3), (41, 1), (55, 3)]:
        put(x, y, '*', 'star')
    put(49, 2, ' .-. ', 'star')
    put(49, 3, '(   )', 'star')
    put(49, 4, ' `-\u2019 ', 'star')

    # Snow-covered mountain, with the summit towards the top right.
    for x in range(WIDTH):
        surface = max(6, min(17, 18 - x // 4))
        for y in range(surface, HEIGHT):
            cells[y][x] = (' ' if y > surface else ('/' if x % 4 == 0 else '_'), 'snow')
    put(40, 8, '/\\', 'ridge')
    put(38, 9, '/  \\', 'ridge')
    put(32, 12, '  /\\     /\\', 'ridge')
    put(30, 13, ' /  \\   /  \\', 'ridge')
    put(15, 16, '  /\\   /\\', 'ridge')
    put(15, 17, ' /__\\ /__\\', 'ridge')
    put(50, 4, 'SUMMIT', 'star')
    put(53, 5, '│', 'cable')

    # Cable rises one row for every eight columns.
    for x in range(2, 56):
        y = 12 - x // 8
        put(x, y, '/' if x % 8 == 0 else '─', 'cable')
    # Each car stays completely on screen, then loops back to the bottom.
    for start in (7, 23, 39):
        x = 5 + (start - 5 + tick) % 48
        y = 12 - x // 8
        put(x, y + 1, '│', 'cable')
        put(x - 1, y + 2, '(•>', 'penguin')
        put(x + 1, y + 2, '>', 'beak')
        put(x - 1, y + 3, '( )', 'penguin')
        put(x - 2, y + 4, '└───┘', 'chair')
    put(2, 1, 'UPHILL ADVENTURES', 'star')

    lines = []
    for row in cells:
        line, current = '', None
        for char, color in row:
            if color != current:
                line += COLORS[color]
                current = color
            line += char
        lines.append(line.rstrip() + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description='Watch penguins ride a snowy chairlift.')
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write('\x1b[?25l\x1b[2J')
        tick = 0
        while True:
            sys.stdout.write('\x1b[H' + frame(tick))
            sys.stdout.flush()
            tick += 1
            time.sleep(0.25)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
