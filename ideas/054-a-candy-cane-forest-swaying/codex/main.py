#!/usr/bin/env python3
"""A little candy cane forest, stirred by a winter breeze."""
import argparse
import math
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\033[0m"
COLORS = {
    "sky": "\033[38;5;18m", "star": "\033[38;5;229m",
    "snow": "\033[38;5;195m", "shadow": "\033[38;5;110m",
    "red": "\033[38;5;203m", "white": "\033[38;5;255m",
    "pine": "\033[38;5;72m", "text": "\033[38;5;152m",
}


def frame(t=0.0):
    """Return a complete, colored 60 by 18 frame for time t."""
    cells = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, char, color):
        if 0 <= x < WIDTH and 0 <= y < HEIGHT:
            cells[y][x] = (char, color)

    for x, y, char in [(3, 2, '✦'), (10, 5, '·'), (15, 1, '✧'),
                       (22, 3, '·'), (31, 1, '✦'), (39, 4, '·'),
                       (47, 2, '✧'), (56, 4, '✦'), (53, 8, '·'),
                       (4, 10, '·'), (26, 7, '✧')]:
        put(x, y, char, 'star')
    for x in range(WIDTH):
        for y in range(15, HEIGHT):
            put(x, y, '·' if (x * 7 + y * 11) % 17 == 0 else ' ', 'snow')
        put(x, 14, '▁' if x % 7 else '˙', 'snow')

    # Small evergreens between the candy canes add depth to the forest.
    for x, base in [(3, 14), (17, 14), (35, 14), (55, 14)]:
        for dy, row in enumerate(('▲', '▲▲▲', '▲▲▲▲▲')):
            for dx, ch in enumerate(row):
                put(x + dx - len(row) // 2, base - 2 + dy, ch, 'pine')
        put(x, base + 1, '│', 'shadow')

    # Each cane bends most at the top; the roots stay planted in the snow.
    for index, (root, height, phase) in enumerate([(9, 9, 0.0), (23, 11, 1.0),
                                                    (41, 10, 2.0), (51, 8, 2.8)]):
        top = 14 - height
        for y in range(top + 2, 15):
            bend = round(math.sin(t * 1.3 + phase) * (14 - y) / height * 2)
            x = root + bend
            color = 'red' if ((y - top + index) // 2) % 2 == 0 else 'white'
            put(x, y, '█', color)
            put(x + 1, y, '█', color)
        bend = round(math.sin(t * 1.3 + phase) * 2)
        x = root + bend
        for dx, dy, ch, color in [(-4, 2, '▟', 'red'), (-4, 3, '█', 'red'),
                                   (-3, 1, '▗', 'red'), (-2, 1, '▀', 'white'),
                                   (-1, 1, '▀', 'white'), (-2, 0, '▄', 'white'),
                                   (-1, 0, '▄', 'white'), (0, 0, '▄', 'red'),
                                   (1, 1, '▜', 'red'), (0, 1, '█', 'white'),
                                   (1, 2, '█', 'white')]:
            put(x + dx, top + dy, ch, color)
        put(root - 1, 15, '⌒', 'shadow')
        put(root + 2, 15, '⌒', 'shadow')

    title = '✧  THE CANDY CANE FOREST  ✧'
    for x, char in enumerate(title, (WIDTH - len(title)) // 2):
        put(x, 17, char, 'text')

    lines = []
    for row in cells:
        line, previous = [], None
        for char, color in row:
            if color != previous:
                line.append(COLORS[color])
                previous = color
            line.append(char)
        lines.append(''.join(line).rstrip() + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        while True:
            sys.stdout.write('\033[H' + frame(time.monotonic()) + '\033[J')
            sys.stdout.flush()
            time.sleep(0.12)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
