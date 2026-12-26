#!/usr/bin/env python3
"""A little winter street, lit one lamp at a time."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\x1b[0m"
COLORS = {
    "sky": "\x1b[38;5;17m", "star": "\x1b[38;5;153m",
    "snow": "\x1b[38;5;195m", "house": "\x1b[38;5;67m",
    "roof": "\x1b[38;5;110m", "window": "\x1b[38;5;222m",
    "dark": "\x1b[38;5;60m", "lamp": "\x1b[38;5;220m",
    "road": "\x1b[38;5;109m", "tree": "\x1b[38;5;73m",
}


def picture(lit=4):
    """Return one colored frame; lit is the number of glowing lamps."""
    cells = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH:
                    cells[y][x + i] = (char, color)

    for x, y in [(3, 1), (13, 3), (22, 1), (31, 2), (42, 1), (54, 3), (58, 1), (7, 5), (37, 4), (2, 6), (15, 5), (27, 5), (45, 5), (58, 6)]:
        put(x, y, '·', 'star')
    put(48, 1, '☾', 'window')
    put(18, 3, 'A WINTER EVENING', 'snow')
    # A row of small houses, with snowy roofs and warm windows.
    for x, y, w in [(2, 8, 12), (17, 7, 13), (33, 8, 11), (47, 7, 11)]:
        put(x, y, '/' + '¯' * (w - 2) + '\\', 'snow')
        for row in range(y + 1, 13):
            put(x, row, '│' + '░' * (w - 2) + '│', 'house')
        put(x + 2, y + 2, '▣', 'window')
        put(x + w - 4, y + 2, '▣', 'window')
        put(x + w // 2, 11, '▯', 'dark')
    # Snowbanks and the quiet road.
    put(0, 13, '▁' * WIDTH, 'snow')
    put(0, 14, ' ' * WIDTH, 'road')
    put(0, 15, '  ·       ·          ·        ·          ·        ·', 'snow')
    put(0, 16, ' ' * WIDTH, 'road')
    put(0, 17, '❄  let the lights lead you home'.ljust(WIDTH), 'snow')
    for index, x in enumerate((8, 22, 37, 52)):
        on = index < lit
        color = 'lamp' if on else 'dark'
        put(x - 1, 8, '✦' if on else ' ', color)
        put(x, 9, '◈' if on else '◇', color)
        put(x, 10, '│', 'dark')
        put(x, 11, '│', 'dark')
        put(x, 12, '│', 'dark')
        put(x, 13, '┴', 'dark')
    lines = []
    for row in cells:
        line, previous = [], None
        for char, color in row:
            if color != previous:
                line.append(COLORS[color])
                previous = color
            line.append(char)
        lines.append(''.join(line) + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print the finished scene and exit')
    args = parser.parse_args()
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write('\x1b[?25l\x1b[2J')
        while True:
            for lit in range(5):
                sys.stdout.write('\x1b[H' + picture(lit))
                sys.stdout.flush()
                time.sleep(1.0 if lit < 4 else 3.0)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
