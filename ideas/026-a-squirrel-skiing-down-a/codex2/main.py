#!/usr/bin/env python3
"""A tiny rooftop ski run, drawn with ANSI colour and terminal characters."""
import argparse
import sys
import time

WIDTH, HEIGHT = 59, 18
RESET = "\x1b[0m"
COLORS = {
    "sky": "\x1b[38;5;110m", "snow": "\x1b[38;5;255m",
    "roof": "\x1b[38;5;67m", "wood": "\x1b[38;5;180m",
    "glow": "\x1b[38;5;221m", "squirrel": "\x1b[38;5;215m",
    "scarf": "\x1b[38;5;203m", "title": "\x1b[38;5;153m",
}


def picture(frame=0):
    """Return a coloured 60 by 18 frame. Animation wraps along the roof."""
    cells = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH and char != ' ':
                    cells[y][x + i] = (char, color)

    put(2, 0, 'THE GREAT ROOFTOP RUN', 'title')
    put(42, 0, '*  .  *', 'glow')
    put(3, 2, '*', 'snow')
    put(52, 2, ' .     *', 'snow')
    put(5, 4, '.       *', 'sky')
    put(49, 5, '*', 'snow')
    # A long, gently descending roof, with a snowy edge and shingled body.
    for x in range(5, 58):
        y = 7 + (x - 5) // 8
        put(x, y, '_' if (x - 5) % 8 else '\\', 'snow')
        for yy in range(y + 1, min(15, HEIGHT)):
            put(x, yy, ' ' if (x + yy * 3) % 7 else '-', 'roof')
    # House facade peeks out below the eaves.
    put(7, 15, '|   []     []             []     []   |', 'wood')
    put(7, 16, '|_____________________________________|', 'wood')
    put(2, 17, '  *     fresh powder & fluffy tails     *', 'title')

    # Keep all four lines of the squirrel just above the roof edge.
    x = 13 + (frame % 25)
    y = 7 + (x - 5) // 8
    put(x - 2, y - 4, ' /\\_/\\    __', 'squirrel')
    put(x - 2, y - 3, '( o.o )  /  )', 'squirrel')
    put(x - 2, y - 2, ' > ^ <  / _/', 'squirrel')
    put(x - 2, y - 1, '  /|\\_//', 'squirrel')
    put(x + 5, y - 1, '~~', 'scarf')
    put(x - 3, y, '  \\====\\__', 'glow')
    return '\n'.join(''.join(COLORS[color] + char if i == 0 or color != row[i-1][1] else char
                          for i, (char, color) in enumerate(row)).rstrip() + RESET
                     for row in cells)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(picture(9))
        return
    try:
        sys.stdout.write('\x1b[?25l\x1b[2J')
        frame = 0
        while True:
            sys.stdout.write('\x1b[H' + picture(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(0.14)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
