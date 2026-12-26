#!/usr/bin/env python3
"""Two turtle doves share a gently swaying swing."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\033[0m"
COLORS = {"sky": "\033[38;5;67m", "star": "\033[38;5;229m",
          "branch": "\033[38;5;137m", "leaf": "\033[38;5;108m",
          "rope": "\033[38;5;180m", "bird": "\033[38;5;255m",
          "beak": "\033[38;5;216m", "heart": "\033[38;5;210m"}


def picture(offset=0):
    """Return a complete colored frame, including its reset codes."""
    cells = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        for i, char in enumerate(text):
            if 0 <= x + i < WIDTH and 0 <= y < HEIGHT:
                cells[y][x + i] = (char, color)

    for x, y in [(3, 2), (11, 5), (19, 2), (40, 3), (52, 5), (57, 2), (7, 11), (50, 11)]:
        put(x, y, '✦', 'star')
    put(3, 0, '  ✿  TWO TURTLE DOVES  ✿', 'star')
    put(0, 1, '━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'branch')
    put(4, 1, '❧', 'leaf')
    put(48, 1, '❧', 'leaf')
    # The ropes converge slightly at their fixed attachment points as the seat sways.
    for y in range(2, 12):
        shift = round(offset * (y - 1) / 10)
        put(19 + shift, y, '│', 'rope')
        put(40 + shift, y, '│', 'rope')
    x = offset
    put(28 + x, 6, '♥', 'heart')
    put(20 + x, 8, '  __       __', 'bird')
    put(20 + x, 9, ' (o )     ( o)', 'bird')
    put(20 + x, 10, ' /|\\_____//|\\', 'bird')
    put(20 + x, 11, '  /_\\     /_\\', 'bird')
    put(25 + x, 9, '›', 'beak')
    put(29 + x, 9, '‹', 'beak')
    put(18 + x, 12, '╰━━━━━━━━━━━━━━━━━━━━━━╯', 'branch')
    put(17, 15, 'a little love takes flight', 'star')
    put(2, 17, '✧', 'star')
    put(56, 17, '✧', 'star')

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


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args(argv)
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        while True:
            for offset in (0, 1, 2, 1, 0, -1, -2, -1):
                sys.stdout.write('\033[H' + picture(offset))
                sys.stdout.flush()
                time.sleep(0.22)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
