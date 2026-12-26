#!/usr/bin/env python3
"""A little cable car ride through the evening mountains."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = '\033[0m'
COLORS = {
    'sky': '\033[38;5;183m', 'star': '\033[38;5;230m',
    'sun': '\033[38;5;222m', 'far': '\033[38;5;103m',
    'snow': '\033[38;5;254m', 'mountain': '\033[38;5;60m',
    'ridge': '\033[38;5;104m', 'tree': '\033[38;5;65m',
    'cable': '\033[38;5;253m', 'car': '\033[38;5;216m',
    'window': '\033[38;5;230m', 'text': '\033[38;5;223m',
}


def frame(step=0):
    """Return a complete, coloured 60 by 18 frame."""
    canvas = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH:
                    canvas[y][x + i] = (char, color)

    # Quiet sky and the last light over the peaks.
    for x, y, s in [(4, 1, '✦'), (19, 2, '·'), (32, 1, '✧'),
                    (49, 2, '✦'), (56, 4, '·'), (10, 5, '·')]:
        put(x, y, s, 'star')
    put(5, 7, '◯', 'sun')
    put(2, 8, '───────', 'sun')

    # Mountain silhouettes, with snow on their upper slopes.
    for x in range(WIDTH):
        far_top = round(12 - 4 * max(0, 1 - abs(x - 21) / 19))
        near_top = round(15 - 11 * max(0, 1 - abs(x - 48) / 29))
        for y in range(far_top, HEIGHT):
            canvas[y][x] = ('▒', 'far')
        for y in range(near_top, HEIGHT):
            color = 'snow' if y < near_top + (2 if near_top < 9 else 0) else 'mountain'
            canvas[y][x] = ('▲' if y == near_top and x == 48 else ('░' if color == 'snow' else '▒'), color)
    put(32, 13, '╱', 'ridge')
    put(37, 12, '╱', 'ridge')
    put(48, 11, '╲', 'ridge')
    put(53, 14, '╲', 'ridge')

    # Cable climbs from the lower left to the summit station.
    def cable_y(x):
        return round(12 - (x - 2) * 8 / 51)
    for x in range(2, 54):
        put(x, cable_y(x), '─', 'cable')
    put(51, 3, '╱▔▔╲', 'snow')
    put(51, 4, '│▣ │', 'window')
    put(50, 5, '┴──┴─', 'snow')

    # Foreground pines frame the valley.
    for x, y in [(1, 14), (5, 15), (56, 13), (53, 15)]:
        put(x, y, '♠', 'tree')
        put(x, y + 1, '│', 'tree')

    # The car advances uphill then returns to the start of its journey.
    x = 8 + (step % 34)
    y = cable_y(x)
    put(x, y, '┬', 'cable')
    put(x, y + 1, '│', 'cable')
    put(x - 3, y + 2, '╭─────╮', 'car')
    put(x - 3, y + 3, '│▣ ▣ ▣│', 'window')
    put(x - 3, y + 4, '╰─────╯', 'car')

    put(0, 17, ' ' * WIDTH, 'sky')
    put(2, 17, 'D U S K   E X P R E S S', 'text')
    put(40, 17, '✦  up we go', 'text')

    lines = []
    for row in canvas:
        line, active = [], None
        for char, color in row:
            if color != active:
                line.append(COLORS[color])
                active = color
            line.append(char)
        lines.append(''.join(line).rstrip() + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(frame(14))
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        step = 0
        while True:
            sys.stdout.write('\033[H' + frame(step))
            sys.stdout.flush()
            step += 1
            time.sleep(0.18)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
