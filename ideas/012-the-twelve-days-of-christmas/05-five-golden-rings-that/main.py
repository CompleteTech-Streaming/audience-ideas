#!/usr/bin/env python3
"""Five little golden rings, turning in a festive night sky."""
import argparse
import math
import sys
import time

RESET = '\x1b[0m'
GOLD = '\x1b[38;5;220m'
PALE = '\x1b[38;5;229m'
DIM = '\x1b[38;5;136m'
BLUE = '\x1b[38;5;110m'
WHITE = '\x1b[38;5;231m'
WIDTH, HEIGHT = 59, 17
CENTERS = ((13, 6), (29, 6), (45, 6), (21, 12), (37, 12))


def frame(tick=0):
    """Return a complete, bounded picture; tick controls rotation and glints."""
    canvas = [[(' ', '') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, char, color):
        if 0 <= x < WIDTH and 0 <= y < HEIGHT:
            canvas[y][x] = (char, color)

    def text(x, y, value, color):
        for i, char in enumerate(value):
            put(x + i, y, char, color)

    text(16, 1, 'F I V E  G O L D E N  R I N G S', PALE)
    text(15, 15, '~  a little holiday magic  ~', BLUE)
    for i, (x, y) in enumerate(((4, 3), (54, 3), (5, 10), (53, 11), (10, 14), (49, 14))):
        put(x, y, ('✦', '·', '✧', '·')[(tick + i) % 4], WHITE if (tick + i) % 4 == 0 else BLUE)

    for i, (cx, cy) in enumerate(CENTERS):
        # The varying projected width gives each ring its own gentle spin.
        phase = tick * 0.22 + i * 0.53
        radius = 2 + round(3 * abs(math.cos(phase)))
        for dx in range(-radius + 2, radius - 1):
            put(cx + dx, cy - 2, '─', DIM)
            put(cx + dx, cy + 2, '─', GOLD)
        for dy in (-1, 0, 1):
            put(cx - radius, cy + dy, '│', DIM)
            put(cx + radius, cy + dy, '│', GOLD)
        for dx, dy, char in ((-radius + 1, -2, '╭'), (radius - 1, -2, '╮'),
                             (-radius + 1, 2, '╰'), (radius - 1, 2, '╯')):
            put(cx + dx, cy + dy, char, GOLD)
        glints = ((cx + radius, cy - 1), (cx + radius - 2, cy + 2),
                  (cx - radius, cy + 1), (cx - radius + 2, cy - 2))
        gx, gy = glints[(tick // 2 + i) % len(glints)]
        put(gx, gy, '✦', WHITE)

    lines = []
    for row in canvas:
        # Reset after each coloured character so trailing blanks stay plain.
        line = ''.join(color + char + RESET if color else char for char, color in row)
        lines.append(line.rstrip())
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write('\x1b[?25l\x1b[2J')
        tick = 0
        while True:
            sys.stdout.write('\x1b[H' + frame(tick) + '\n')
            sys.stdout.flush()
            tick += 1
            time.sleep(0.12)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
