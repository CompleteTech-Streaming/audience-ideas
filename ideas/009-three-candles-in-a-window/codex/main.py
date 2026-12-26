#!/usr/bin/env python3
"""A quiet winter window, lit by three flickering candles."""
import argparse
import sys
import time

WIDTH, HEIGHT = 52, 16
RESET = "\033[0m"
COLORS = {
    "sky": "\033[38;5;110m", "frame": "\033[38;5;180m",
    "snow": "\033[38;5;195m", "cat": "\033[38;5;60m",
    "wax": "\033[38;5;230m", "flame": "\033[38;5;214m",
    "glow": "\033[38;5;221m", "accent": "\033[38;5;174m",
}


def picture(tick=0):
    """Return a complete, colored frame with no terminal control movements."""
    cells = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        for i, char in enumerate(text):
            if 0 <= x + i < WIDTH and 0 <= y < HEIGHT:
                cells[y][x + i] = (char, color)

    put(2, 0, '╔' + '═' * 46 + '╗', 'frame')
    for y in range(1, 14):
        put(2, y, '║', 'frame')
        put(49, y, '║', 'frame')
    put(2, 14, '╚' + '═' * 46 + '╝', 'frame')
    put(5, 15, '   A little light on a winter night', 'accent')
    for x, y, star in [(7, 2, '✦'), (16, 4, '·'), (22, 2, '✧'),
                       (36, 2, '·'), (44, 4, '✦'), (9, 7, '·'),
                       (41, 7, '✧'), (14, 9, '·')]:
        put(x, y, star, 'snow')
    put(26, 1, '│', 'frame')
    for y in range(2, 14):
        put(26, y, '│', 'frame')
    # The cat is inside the window, behind the candles on the sill.
    for y, row in enumerate([
        '     /\\   /\\',
        '    /  \\_/  \\',
        '   (         )',
        '    \\       /',
        '     /     \\',
        '    /       \\',
        '   /         \\    __',
        '  /           \\__/  )',
        ' (_________________/',
    ], start=4):
        put(24, y, row, 'cat')
    # Foreground candles mask parts of the silhouette.
    for index, (x, top) in enumerate(((12, 9), (25, 7), (38, 9))):
        put(x, top - 2, ('✦', '•', '✧')[(tick + index) % 3], 'glow')
        put(x, top - 1, ('▲', '♦', '▲')[(tick + index) % 3], 'flame')
        put(x - 1, top, '┌─┐', 'wax')
        for y in range(top + 1, 13):
            put(x - 1, y, '│ │', 'wax')
        put(x - 1, 13, '└─┘', 'wax')
    lines = []
    for row in cells:
        line, current = [], None
        for char, color in row:
            if color != current:
                line.append(COLORS[color])
                current = color
            line.append(char)
        lines.append(''.join(line).rstrip() + RESET)
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args(argv)
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write('\033[?25l')
        tick = 0
        while True:
            sys.stdout.write(('\033[H' if tick else '\033[2J\033[H') + picture(tick))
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
