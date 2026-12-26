#!/usr/bin/env python3
"""A tiny moonlit sled ride for an ANSI terminal."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\x1b[0m"
COLORS = {"sky": "\x1b[38;5;17m", "star": "\x1b[38;5;223m",
          "moon": "\x1b[38;5;229m", "snow": "\x1b[38;5;153m",
          "tree": "\x1b[38;5;66m", "hedge": "\x1b[38;5;180m",
          "sled": "\x1b[38;5;203m", "title": "\x1b[38;5;189m"}


def picture(frame=0):
    """Return a complete, bounded ANSI picture for any animation frame."""
    cells = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH and char != ' ':
                    cells[y][x + i] = (char, color)

    put(2, 0, 'A LITTLE MOONLIT RIDE', 'title')
    for x, y, char in [(5, 3, '.'), (13, 2, '*'), (22, 4, '.'), (33, 2, '+'),
                       (39, 5, '.'), (53, 2, '*'), (57, 6, '.'), (8, 7, '+')]:
        put(x, y, char, 'star')
    for y, line in enumerate(['  .--. ', " /    \\", '|      |', ' \\    /', "  '--'"], 2):
        put(43, y, line, 'moon')
    # A rolling hill, with a second drift in the foreground.
    for y, line in [(8, '___'), (9, '   `----.__'), (10, '           `----.__'),
                    (11, '                   `----.__'), (12, '                           `----.__'),
                    (13, '                                   `----.__'),
                    (14, '                                           `----.__'),
                    (15, '                                                   `--------')]:
        put(0, y, line, 'snow')
    for x, y in [(6, 12), (13, 14), (30, 15), (47, 16)]:
        put(x, y, '.', 'snow')
    for x, y in [(3, 5), (53, 10)]:
        put(x, y, '  /\\', 'tree')
        put(x, y + 1, ' /  \\', 'tree')
        put(x, y + 2, '/_||_\\', 'tree')
    # A short looping ride, moving down the hill with the sled.
    step = frame % 12
    x = 10 + step * 2
    y = 6 + (x - 10) // 8
    put(x, y, '  /\\/\\/\\', 'hedge')
    put(x, y + 1, ' (  o  . )', 'hedge')
    put(x, y + 2, '  \\___^_/ ', 'hedge')
    put(x - 1, y + 3, '  \\_______/', 'sled')
    put(x - 1, y + 4, '   `-----\'  ~', 'sled')
    put(2, 17, '  *   SWISH!                         sweet dreams  *', 'title')

    lines = []
    for row in cells:
        result, current = [], None
        for char, color in row:
            if color != current:
                result.append(COLORS[color])
                current = color
            result.append(char)
        lines.append(''.join(result).rstrip() + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(picture(4))
        return
    try:
        sys.stdout.write('\x1b[?25l\x1b[2J')
        frame = 0
        while True:
            sys.stdout.write('\x1b[H' + picture(frame))
            sys.stdout.flush()
            time.sleep(0.16)
            frame += 1
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
