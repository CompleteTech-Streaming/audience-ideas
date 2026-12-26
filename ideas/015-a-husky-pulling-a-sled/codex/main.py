#!/usr/bin/env python3
"""A little winter journey, drawn with ANSI colours."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\033[0m"
COLORS = {
    'sky': '\033[38;5;153m', 'star': '\033[38;5;230m',
    'tree': '\033[38;5;115m', 'trunk': '\033[38;5;137m',
    'snow': '\033[38;5;255m', 'dog': '\033[38;5;252m',
    'dark': '\033[38;5;60m', 'sled': '\033[38;5;173m',
    'accent': '\033[38;5;203m',
}


def frame(tick=0, color=True):
    """Return a complete 60 by 18 scene; tick scrolls the forest."""
    cells = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, ink):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH and char != ' ':
                    cells[y][x + i] = (char, ink)

    for x, y in [(4, 1), (17, 3), (28, 1), (39, 4), (55, 2), (49, 1)]:
        put(x, y, '✦' if y == 1 else '·', 'star')
    put(2, 0, 'THE NORTHERN TRAIL', 'star')
    put(48, 3, '☾', 'star')
    # The forest scrolls behind the team. Clipping keeps every frame in bounds.
    for base in range(-20, WIDTH + 20, 15):
        x = base - tick % 15
        for y, line in enumerate(['   /\\', '  /  \\', ' / /\\ \\', '/_/  \\_\\']):
            put(x, 7 + y, line, 'tree')
        put(x + 3, 11, '||', 'trunk')
    put(0, 15, '~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~', 'snow')
    for y in range(9, 15):
        for x in range(2, 43):
            cells[y][x] = (' ', 'sky')
    put(0, 16, '____________________________________________________________', 'snow')
    put(4, 17, '❄   a little journey through the snow   ❄', 'sky')

    # Sled trails behind the right-facing husky.
    put(5, 10, '  ______', 'sled')
    put(5, 11, ' /______\\', 'sled')
    put(5, 12, '   |  |', 'sled')
    put(4, 13, '___|__|____', 'sled')
    put(3, 14, '\\___________/', 'sled')
    put(13, 10, '--------', 'accent')
    put(21, 9,  '          /\\_/\\', 'dog')
    put(21, 10, '   ______( o.o )', 'dog')
    put(21, 11, r'  /      \ | ^ |', 'dog')
    put(21, 12, r' /  /\\  \|_♥_|', 'dog')
    put(21, 13, ' \\_/  \\_/  \\_/', 'dark')
    put(43, 14, '·  ❄  ·', 'snow')
    rows = []
    for row in cells:
        if not color:
            rows.append(''.join(char for char, _ in row).rstrip())
            continue
        parts, active = [], None
        for char, ink in row:
            if ink != active:
                parts.append(COLORS[ink])
                active = ink
            parts.append(char)
        rows.append(''.join(parts).rstrip() + RESET)
    return '\n'.join(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args(argv)
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        tick = 0
        while True:
            sys.stdout.write('\033[H' + frame(tick))
            sys.stdout.flush()
            tick += 1
            time.sleep(0.18)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
