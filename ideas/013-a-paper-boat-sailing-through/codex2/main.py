#!/usr/bin/env python3
"""A little paper boat under a shower of stars."""
import argparse
import math
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\x1b[0m"
COLORS = {
    "frame": "\x1b[38;5;60m", "title": "\x1b[38;5;153m",
    "dim": "\x1b[38;5;67m", "star": "\x1b[38;5;230m",
    "gold": "\x1b[38;5;221m", "paper": "\x1b[38;5;230m",
    "fold": "\x1b[38;5;180m", "water": "\x1b[38;5;74m",
    "foam": "\x1b[38;5;117m",
}


def render(frame=0):
    """Return one colored, 60 by 18 picture; frame controls the motion."""
    cells = [[(' ', 'dim') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for i, ch in enumerate(text):
                if 0 <= x + i < WIDTH:
                    cells[y][x + i] = (ch, color)

    put(0, 0, '╭' + '─' * 58 + '╮', 'frame')
    for y in range(1, HEIGHT - 1):
        put(0, y, '│', 'frame')
        put(59, y, '│', 'frame')
    put(0, 17, '╰' + '─' * 58 + '╯', 'frame')
    put(3, 1, '✦  A PAPER BOAT', 'title')
    put(42, 1, 'STARFALL  ✦', 'title')

    # The stars descend at different speeds and loop through the sky.
    stars = [(5, 2, 1), (14, 5, 2), (24, 2, 1), (35, 5, 3),
             (47, 2, 2), (54, 6, 1), (9, 8, 3), (29, 8, 2),
             (42, 8, 1), (19, 3, 3), (51, 4, 3)]
    for n, (x, y, speed) in enumerate(stars):
        y = 2 + (y - 2 + frame // speed) % 9
        put(x, y, '✦' if n % 3 == 0 else '·', 'gold' if n % 3 == 0 else 'star')
        if n % 3 == 0 and y > 2:
            put(x - 1, y - 1, '╲', 'dim')

    # Gentle water spans the lower third of the picture.
    for y in range(11, 17):
        for x in range(2, 58):
            if (x * 7 + y * 13 + frame // 2) % 19 == 0:
                put(x, y, '˜', 'foam')
            elif (x + y * 3 + frame // 3) % 11 == 0:
                put(x, y, '·', 'water')
    put(3, 11, '~  ~    ~     ~    ~    ~     ~    ~    ~    ~', 'water')
    put(5, 15, '~       ~      ~       ~       ~       ~       ~', 'water')

    # The folded sail and hull move together, just above the waves.
    x = 21 + round(3 * math.sin(frame / 8))
    put(x + 8, 6,  '│╲', 'fold')
    put(x + 8, 7,  '│ ╲', 'paper')
    put(x + 7, 8,  '╱│  ╲', 'paper')
    put(x + 6, 9,  '╱_│___╲', 'paper')
    put(x, 10,      '╲      │       ╱', 'paper')
    put(x + 1, 11,  '╲____________╱', 'paper')
    put(x + 3, 12,  '~  ~  ~  ~', 'foam')
    put(2, 16, ' ' * 56, 'dim')
    put(3, 16, 'a little voyage through the night', 'dim')

    lines = []
    for row in cells:
        current = None
        parts = []
        for ch, color in row:
            if color != current:
                parts.append(COLORS[color])
                current = color
            parts.append(ch)
        lines.append(''.join(parts) + RESET)
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args(argv)
    if args.once:
        print(render())
        return
    try:
        sys.stdout.write('\x1b[?25l\x1b[2J')
        frame = 0
        while True:
            sys.stdout.write('\x1b[H' + render(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(0.16)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
