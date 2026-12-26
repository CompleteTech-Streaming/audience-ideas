#!/usr/bin/env python3
"""A tiny winter rooftop ride, drawn with ANSI terminal colours."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = '\033[0m'
SKY, SNOW, ROOF, WOOD, SQUIRREL, GOLD = (
    '\033[38;5;110m', '\033[38;5;231m', '\033[38;5;67m',
    '\033[38;5;137m', '\033[38;5;173m', '\033[38;5;220m',
)


def frame(step=0):
    """Return one complete, coloured frame, without terminal cursor controls."""
    cells = [[(' ', SKY) for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, colour):
        if 0 <= y < HEIGHT:
            for offset, char in enumerate(text):
                if 0 <= x + offset < WIDTH:
                    cells[y][x + offset] = (char, colour)

    # A gentle roof descends one row for every four columns.
    for x in range(WIDTH):
        top = 7 + x // 4
        if top < HEIGHT:
            put(x, top, '▄', SNOW)
            for y in range(top + 1, HEIGHT):
                put(x, y, '▰' if (x + 2 * y) % 7 == 0 else '▒', ROOF)

    for x, y in ((3, 1), (15, 3), (28, 1), (39, 4), (52, 2), (57, 6)):
        put(x, y, '✦' if (x + step // 5) % 2 else '·', SNOW)
    put(36, 1, '☾', GOLD)
    put(2, 4, '❄', SNOW)
    put(48, 5, '❄', SNOW)
    put(38, 8, 'swoosh!', SKY)

    # Keep the skier clear of the top and right edges on every animation frame.
    x = 8 + (step % 25)
    y = 7 + x // 4
    put(x - 4, y - 5, ' .--.', SQUIRREL)
    put(x - 5, y - 4, '(    )', SQUIRREL)
    put(x - 4, y - 3, '(\\  (•>', SQUIRREL)
    put(x - 4, y - 2, ' \\__( )', SQUIRREL)
    put(x - 1, y - 1, ' /  \\', WOOD)
    put(x - 2, y, '╲══════╲', GOLD)
    put(2, 17, '  a little rooftop adventure', SNOW)

    lines = []
    for row in cells:
        line, active = '', None
        for char, colour in row:
            if colour != active:
                line += colour
                active = colour
            line += char
        lines.append(line + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(frame(8))
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        step = 0
        while True:
            sys.stdout.write('\033[H' + frame(step))
            sys.stdout.flush()
            step += 1
            time.sleep(0.12)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
