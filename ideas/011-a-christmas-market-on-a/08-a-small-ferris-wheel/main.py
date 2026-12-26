#!/usr/bin/env python3
"""A little Ferris wheel turning in a snowy evening."""
import argparse
import math
import sys
import time

WIDTH, HEIGHT = 58, 18
RESET = '\x1b[0m'
COLORS = ('\x1b[91m', '\x1b[93m', '\x1b[96m', '\x1b[95m',
          '\x1b[92m', '\x1b[94m', '\x1b[91m', '\x1b[93m')


def render(frame=0):
    """Return one complete, coloured scene, without terminal control codes."""
    canvas = [[(' ', '') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color=''):
        for i, char in enumerate(text):
            if 0 <= x + i < WIDTH and 0 <= y < HEIGHT:
                canvas[y][x + i] = (char, color)

    def line(x0, y0, x1, y1, color):
        steps = max(abs(x1 - x0), abs(y1 - y0))
        for n in range(steps + 1):
            x = round(x0 + (x1 - x0) * n / max(steps, 1))
            y = round(y0 + (y1 - y0) * n / max(steps, 1))
            char = '─' if y0 == y1 else ('│' if x0 == x1 else ('╲' if (x1-x0)*(y1-y0) > 0 else '╱'))
            put(x, y, char, color)

    dim = '\x1b[38;5;110m'
    gold = '\x1b[38;5;220m'
    snow = '\x1b[38;5;159m'
    for x, y in ((3, 1), (12, 3), (51, 2), (55, 6), (4, 8), (48, 8), (9, 12), (54, 13), (16, 6)):
        put(x, (y + frame // 3) % 14, '·', snow)
    put(2, 2, '✦', gold)
    put(49, 4, '✦', gold)
    put(18, 0, 'THE LITTLE WHEEL', gold)

    cx, cy = 29, 7
    points = []
    for i in range(8):
        angle = -math.pi / 2 + i * math.pi / 4 + frame * math.pi / 24
        points.append((round(cx + 14 * math.cos(angle)), round(cy + 5 * math.sin(angle))))
    for i, (x, y) in enumerate(points):
        nx, ny = points[(i + 1) % len(points)]
        line(x, y, nx, ny, dim)
        line(cx, cy, x, y, dim)
    line(cx, cy, 22, 15, dim)
    line(cx, cy, 36, 15, dim)
    put(cx, cy, '✺', gold)
    for i, (x, y) in enumerate(points):
        put(x, y, '●', gold)
        put(x - 1, y + 1, '╰─╯', COLORS[i])
        put(x - 1, y, '[', COLORS[i])
        put(x + 1, y, ']', COLORS[i])

    put(0, 16, '❄' + '─' * 56 + '❄', snow)
    put(3, 15, '♠', '\x1b[92m')
    put(6, 15, '♠', '\x1b[92m')
    put(47, 15, '♠', '\x1b[92m')
    put(51, 15, '♠', '\x1b[92m')
    put(17, 17, 'a merry little ride', gold)

    rows = []
    for row in canvas:
        result, active = '', ''
        for char, color in row:
            if color != active:
                result += (color or RESET)
                active = color
            result += char
        rows.append(result.rstrip() + RESET)
    return '\n'.join(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(render())
        return
    try:
        sys.stdout.write('\x1b[?25l')
        frame = 0
        while True:
            sys.stdout.write('\x1b[H' + render(frame) + '\n')
            sys.stdout.flush()
            frame += 1
            time.sleep(0.18)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
