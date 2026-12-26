#!/usr/bin/env python3
"""A tiny winter rooftop, with one adventurous squirrel."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\x1b[0m"
COLORS = {
    "sky": "\x1b[38;5;75m", "snow": "\x1b[38;5;231m",
    "moon": "\x1b[38;5;229m", "squirrel": "\x1b[38;5;215m",
    "dark": "\x1b[38;5;137m", "window": "\x1b[38;5;221m",
    "red": "\x1b[38;5;203m",
}


def frame(step=0):
    """Return a complete, colored frame; step selects the skier's position."""
    grid = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        for i, char in enumerate(text):
            if 0 <= x + i < WIDTH and 0 <= y < HEIGHT:
                grid[y][x + i] = (char, color)

    for x, y in [(3, 1), (13, 3), (23, 1), (35, 2), (48, 1),
                 (55, 4), (5, 5), (30, 4), (42, 5), (17, 6)]:
        put(x, y, '✦' if x % 2 else '·', 'sky')
    put(51, 1, '☾', 'moon')
    put(2, 0, 'S N O W   D A Y', 'snow')

    # The roof descends one row for every six columns.
    for x in range(WIDTH):
        roof = 7 + x // 6
        for y in range(roof + 1, HEIGHT):
            put(x, y, '░', 'dark')
        put(x, roof, '▰' if x % 6 == 0 else '━', 'snow')
    put(4, 12, '┌────┐', 'dark')
    put(4, 13, '│ *  │', 'window')
    put(4, 14, '└────┘', 'dark')
    put(17, 14, '┌────┐', 'dark')
    put(17, 15, '│ ▪▪ │', 'window')
    put(17, 16, '└────┘', 'dark')

    x = 8 + (step % 31)
    y = 7 + x // 6
    put(x - 2, y - 5, '  /\\_/\\', 'squirrel')
    put(x - 2, y - 4, ' ( •ᴥ•)', 'squirrel')
    put(x - 2, y - 3, '  /|o|', 'red')
    put(x - 2, y - 2, ' ( /  )~', 'squirrel')
    put(x - 2, y - 1, '  /  /', 'squirrel')
    put(x - 3, y, ' ╱══════╲', 'window')

    lines = []
    for row in grid:
        last = None
        parts = []
        # Omit trailing spaces without losing the last color reset.
        while row and row[-1][0] == ' ':
            row.pop()
        for char, color in row:
            if color != last:
                parts.append(COLORS[color])
                last = color
            parts.append(char)
        lines.append(''.join(parts) + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(frame(15))
        return
    try:
        sys.stdout.write('\x1b[?25l\x1b[2J')
        step = 0
        while True:
            sys.stdout.write('\x1b[H' + frame(step).replace('\n', '\x1b[K\n') + '\x1b[K')
            sys.stdout.flush()
            step += 1
            time.sleep(0.12)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
