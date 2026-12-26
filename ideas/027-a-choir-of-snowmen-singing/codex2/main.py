#!/usr/bin/env python3
"""A tiny winter choir, drawn with ANSI colours in a 60 by 18 terminal."""
import argparse
import sys
import time

RESET = '\033[0m'
COLORS = {'snow': '\033[97m', 'blue': '\033[94m', 'gold': '\033[93m',
          'dark': '\033[90m', 'red': '\033[91m', 'cyan': '\033[96m'}
WIDTH, HEIGHT = 60, 18


def frame(tick=0):
    """Return a complete frame; all drawing is clipped to the canvas."""
    canvas = [[(' ', 'blue') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        for offset, char in enumerate(text):
            if 0 <= x + offset < WIDTH and 0 <= y < HEIGHT:
                canvas[y][x + offset] = (char, color)

    for x, y in [(3, 1), (16, 3), (26, 1), (38, 3), (55, 1),
                 (7, 7), (22, 6), (42, 7), (57, 9)]:
        put(x, y, '·' if (x + tick) % 3 else '✦', 'blue')
    put(19, 0, 'THE SNOWFALL CHOIR', 'cyan')
    put(47, 2, '  .-.-.', 'gold')
    put(47, 3, ' /     \\', 'gold')
    put(47, 4, '|  ✦  |', 'gold')
    put(47, 5, ' \\___/', 'gold')
    put(47, 6, '   │', 'dark')
    for y in range(7, 15):
        put(50, y, '│', 'dark')
    put(48, 15, '──┴──', 'dark')
    # The singers' scarves, faces and buttons are coloured independently.
    for x, scarf in [(7, 'red'), (22, 'cyan'), (36, 'red')]:
        put(x + 2, 5, ' _===_', 'dark')
        put(x + 2, 6, '  ___', 'dark')
        put(x + 2, 7, ' (• •)', 'snow')
        put(x + 2, 8, ' ( ᴗ )' if tick % 2 else ' ( o )', 'snow')
        put(x + 1, 9, ' /', 'snow')
        put(x + 3, 9, '════', scarf)
        put(x + 7, 9, '\\', 'snow')
        put(x, 10, '/  ( • )  \\', 'snow')
        put(x + 1, 11, '  (  •  )', 'snow')
        put(x + 1, 12, ' (   •   )', 'snow')
        put(x + 1, 13, ' (_______)', 'snow')
        put(x + 8, 10, '▌', scarf)
    for x, y, note in [(13, 4, '♪'), (29, 3, '♫'), (41, 4, '♪')]:
        put(x, y - (tick % 2), note, 'gold')
    put(0, 14, '  _ . _ . _ . _ . _ . _ . _ . _ . _ . _ . _ . _ . _ . _', 'blue')
    put(4, 16, '❄   a little song for a snowy night   ❄', 'cyan')
    return '\n'.join(''.join(COLORS[color] + char if i == 0 or color != row[i-1][1]
                             else char for i, (char, color) in enumerate(row)).rstrip() + RESET
                     for row in canvas)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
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
            time.sleep(0.6)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
