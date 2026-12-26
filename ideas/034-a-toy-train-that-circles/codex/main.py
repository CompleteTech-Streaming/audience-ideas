#!/usr/bin/env python3
"""A tiny Christmas railway for an ANSI-compatible terminal."""
import argparse
import math
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = '\x1b[0m'
COLORS = {
    'snow': '\x1b[37m', 'dim': '\x1b[90m', 'green': '\x1b[32m',
    'gold': '\x1b[93m', 'red': '\x1b[91m', 'blue': '\x1b[96m',
    'brown': '\x1b[33m', 'white': '\x1b[97m',
}


def draw(frame=0):
    """Return one complete, colored frame, including no cursor controls."""
    canvas = [[(' ', None) for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        for dx, char in enumerate(text):
            if 0 <= x + dx < WIDTH and 0 <= y < HEIGHT:
                canvas[y][x + dx] = (char, color)

    # The railway is a flattened oval. Cars follow the same closed path.
    path = []
    for i in range(96):
        angle = 2 * math.pi * i / 96
        point = (round(29 + 24 * math.cos(angle)), round(13 + 3 * math.sin(angle)))
        if not path or point != path[-1]:
            path.append(point)
    for x, y in path:
        put(x, y, '·', 'dim')

    put(3, 1, '✦', 'gold')
    put(49, 2, '✧', 'gold')
    put(9, 5, '❄', 'blue')
    put(51, 7, '✦', 'blue')
    put(21, 0, 'CHRISTMAS EXPRESS', 'white')
    put(29, 2, '★', 'gold')
    tree = [
        '       /\\       ',
        '      /o \\      ',
        '     /  ✦ \\     ',
        '    /o    o\\    ',
        '   /  ✧     \\   ',
        '  /o     o   \\  ',
        ' /    ✦     o \\ ',
        '/______________\\',
    ]
    for y, line in enumerate(tree, 3):
        for x, char in enumerate(line, 22):
            color = 'red' if char == 'o' else 'gold' if char in '✦✧' else 'green'
            put(x, y, char, color)
    put(28, 11, '|||', 'brown')
    put(25, 12, '[+]', 'red')
    put(32, 12, '[+]', 'blue')

    # Separate cars by a few path positions, so the whole train moves.
    for offset, glyph, color in [(12, '[#]', 'blue'), (6, '[#]', 'red'), (0, '<●>', 'gold')]:
        x, y = path[(frame - offset) % len(path)]
        put(x - 1, y, glyph, color)
    put(19, 17, '✧  ALL ABOARD!  ✧', 'white')

    lines = []
    for row in canvas:
        line, active = '', None
        for char, color in row:
            if color != active:
                line += COLORS[color] if color else RESET
                active = color
            line += char
        if active:
            line += RESET
        lines.append(line.rstrip())
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one picture and exit')
    args = parser.parse_args(argv)
    if args.once:
        print(draw())
        return
    try:
        sys.stdout.write('\x1b[?25l\x1b[2J')
        frame = 0
        while True:
            sys.stdout.write('\x1b[H' + draw(frame) + '\n')
            sys.stdout.flush()
            frame += 1
            time.sleep(0.12)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
