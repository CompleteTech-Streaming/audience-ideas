#!/usr/bin/env python3
"""A little warm window scene for a cold terminal."""
import argparse
import sys
import time

RESET = "\033[0m"
BLUE = "\033[38;5;111m"
SNOW = "\033[38;5;231m"
GOLD = "\033[38;5;222m"
CAT = "\033[38;5;215m"
WARM = "\033[38;5;173m"
DIM = "\033[38;5;110m"


def frame(tick=0):
    """Return one complete, coloured scene, with deterministic falling snow."""
    width, height = 54, 17
    canvas = [[(' ', RESET) for _ in range(width)] for _ in range(height)]

    def put(x, y, text, colour):
        for i, char in enumerate(text):
            if 0 <= x + i < width and 0 <= y < height:
                canvas[y][x + i] = (char, colour)

    put(3, 0, '  a little warmth on a snowy night', GOLD)
    put(4, 2, '╭──────────────────────────────────────╮', BLUE)
    for y in range(3, 10):
        put(4, y, '│', BLUE)
        put(43, y, '│', BLUE)
        put(24, y, '│', BLUE)
    put(4, 10, '╰──────────────────────────────────────╯', BLUE)
    # Snow moves down the two panes at different speeds and wraps at the sill.
    for x, y, speed in [(8, 0, 1), (14, 3, 1), (20, 5, 2), (28, 2, 1),
                        (34, 4, 2), (40, 1, 1), (11, 5, 2), (37, 6, 1)]:
        put(x, 3 + (y + tick * speed) % 7, '✻' if x % 2 else '·', SNOW)
    put(8, 9, '⌢⌢⌢⌢⌢⌢⌢⌢⌢⌢⌢⌢⌢⌢⌢', DIM)
    put(27, 9, '⌢⌢⌢⌢⌢⌢⌢⌢⌢⌢⌢⌢⌢⌢', DIM)
    put(31, 5, 'z', GOLD)
    put(33, 4, 'z', GOLD)
    put(15, 10, ' /\\_/\\', CAT)
    put(14, 11, '( -.- )  .-~~~~-.' if tick % 2 == 0 else '( -.- )  .-~~~~~.', CAT)
    put(14, 12, r' /   \_\/        )', CAT)
    put(15, 13, r'\_____/\_______/ ', CAT)
    put(8, 14, '╔══════════════════════════════╗', WARM)
    put(8, 15, '║  │ │ │ │ │ │ │ │ │ │ │ │  ║', WARM)
    put(8, 16, '╚══╧═╧═╧═╧═╧═╧═╧═╧═╧═╧═╧═╧══╝', WARM)
    lines = []
    for row in canvas:
        # Trim only blank space; ANSI codes do not count towards visible width.
        while row and row[-1][0] == ' ':
            row.pop()
        line, current = '', None
        for char, colour in row:
            if colour != current:
                line += colour
                current = colour
            line += char
        lines.append(line + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one picture and exit')
    args = parser.parse_args()
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        tick = 0
        while True:
            sys.stdout.write('\033[H' + frame(tick) + '\n')
            sys.stdout.flush()
            tick += 1
            time.sleep(0.45)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
