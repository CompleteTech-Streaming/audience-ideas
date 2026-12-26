#!/usr/bin/env python3
"""A tiny paper-star stall for a winter terminal."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\x1b[0m"
COLORS = {
    "sky": "\x1b[38;5;110m", "snow": "\x1b[38;5;255m",
    "wood": "\x1b[38;5;137m", "roof": "\x1b[38;5;167m",
    "gold": "\x1b[38;5;220m", "warm": "\x1b[38;5;222m",
    "dim": "\x1b[38;5;180m", "sign": "\x1b[38;5;230m",
}


def frame(tick=0):
    """Return a complete, coloured 60 by 18 winter scene."""
    canvas = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH:
                    canvas[y][x + i] = (char, color)

    # Snow moves behind the stall, never obscuring its details.
    for x, y in [(3, 1), (10, 4), (18, 2), (27, 0), (37, 3),
                 (48, 1), (56, 4), (5, 9), (54, 10), (13, 13), (58, 15)]:
        put((x + tick // 3) % WIDTH, (y + tick) % 16, '·', 'sky')
    # Distant firs frame the warm stall.
    for x in (4, 50):
        put(x + 2, 10, '△', 'sky')
        put(x + 1, 11, '/_\\', 'sky')
        put(x, 12, '/___\\', 'sky')
        put(x + 2, 13, '│', 'wood')
    put(15, 2, '      .-~~~~~~~~~~~~-.', 'snow')
    put(15, 3, '     /  *  *  *  *   \\', 'roof')
    put(15, 4, '    /__________________\\', 'roof')
    put(15, 5, '    |  PAPER  STARS   |', 'sign')
    put(15, 6, '    |------------------|', 'wood')
    for y in range(7, 14):
        put(19, y, '|', 'wood')
        put(38, y, '|', 'wood')
    put(22, 7, '|     |     |', 'dim')
    glow = 'gold' if tick % 4 < 2 else 'warm'
    put(21, 8, '\\|/   \\|/   \\|/', glow)
    put(20, 9, '--✦-- --✶-- --✦--', glow)
    put(21, 10, '/|\\   /|\\   /|\\', glow)
    put(22, 11, '·     ·     ·', 'dim')
    put(20, 12, '  wrapped in light', 'warm')
    put(17, 13, '  ====================', 'wood')
    put(17, 14, '  |  ✧   ✧   ✧   ✧  |', 'gold')
    put(17, 15, '  |__________________|', 'wood')
    put(0, 16, '  ~~~   ~~~~~     ~~~~     ~~~~~   ~~~~     ~~~~~   ~~~', 'snow')
    put(0, 17, '       a little light for a snowy evening', 'sky')

    lines = []
    for row in canvas:
        line, active = '', None
        for char, color in row:
            if color != active:
                line += COLORS[color]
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
        sys.stdout.write('\x1b[?25l')
        tick = 0
        while True:
            sys.stdout.write('\x1b[H' + frame(tick) + '\n')
            sys.stdout.flush()
            tick += 1
            time.sleep(0.4)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
