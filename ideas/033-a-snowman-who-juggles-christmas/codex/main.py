"""A little snowman and a never-ending ornament cascade."""
import argparse
import math
import sys
import time

WIDTH, HEIGHT = 56, 18
RESET = "\x1b[0m"
COLORS = {"snow": "\x1b[97m", "dim": "\x1b[36m", "gold": "\x1b[93m",
          "red": "\x1b[91m", "green": "\x1b[92m", "blue": "\x1b[94m"}


def frame(tick=0):
    """Return one complete, colored frame, without terminal-control commands."""
    cells = [[(' ', '') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for offset, char in enumerate(text):
                if 0 <= x + offset < WIDTH:
                    cells[y][x + offset] = (char, COLORS[color])

    for x, y in [(4, 2), (12, 5), (48, 3), (52, 8), (8, 11), (45, 12), (15, 8)]:
        put(x, y, '.', 'dim')
    put(18, 0, '*  SNOW DAY SHOW  *', 'gold')
    put(5, 4, '+', 'gold')
    put(49, 6, '+', 'gold')
    put(21, 7, '   _===_   ', 'snow')
    put(21, 8, '   (o o)   ', 'snow')
    put(21, 9, '   ( :> )  ', 'snow')
    put(21, 10, '  /|###|\\  ', 'red')
    put(21, 11, ' / ( : ) \\ ', 'snow')
    put(18, 12, '\\__/ (  :  ) \\__/', 'snow')
    put(24, 13, '(   :   )', 'snow')
    put(23, 14, '(_________)', 'snow')
    put(0, 15, '  ~~~~~~  ~~~~~~~~~  ~~~~~~~~~~~  ~~~~~~~  ~~~~~~', 'dim')
    put(13, 16, 'a little holiday juggling', 'gold')
    put(15, 17, '  *  catch the cheer  *', 'dim')

    # Three balls follow the same arc, evenly spaced around the loop.
    for index, color in enumerate(('red', 'gold', 'green')):
        phase = ((tick / 24) + index / 3) % 1
        x = round(13 + 27 * phase)
        y = round(7 - 5 * math.sin(math.pi * phase))
        put(x, y, 'o', color)
        put(x, y - 1, "'", color)

    lines = []
    for row in cells:
        line = ''
        active = ''
        for char, color in row:
            if color != active:
                line += color or RESET
                active = color
            line += char
        lines.append(line.rstrip() + RESET)
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args(argv)
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write('\x1b[2J\x1b[?25l')
        tick = 0
        while True:
            sys.stdout.write('\x1b[H' + frame(tick))
            sys.stdout.flush()
            tick += 1
            time.sleep(0.1)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
