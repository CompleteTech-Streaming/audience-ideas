#!/usr/bin/env python3
"""A snowy clock tower, counting down to the next local midnight."""
import argparse
import datetime as dt
import math
import random
import sys
import time

WIDTH, HEIGHT = 59, 18
RESET = '\033[0m'
COLORS = {'sky': '\033[38;5;110m', 'snow': '\033[38;5;255m',
          'stone': '\033[38;5;145m', 'gold': '\033[38;5;221m',
          'pine': '\033[38;5;108m', 'light': '\033[38;5;230m'}


def until_midnight(now):
    tomorrow = now.date() + dt.timedelta(days=1)
    return dt.datetime.combine(tomorrow, dt.time.min) - now.replace(tzinfo=None)


def render(now, frame=0):
    """Return a complete coloured frame; all coordinates are terminal cells."""
    cells = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH:
                    cells[y][x + i] = (char, color)

    # Seeded flakes drift down at different speeds, without flickering randomly.
    rng = random.Random(16)
    for _ in range(72):
        x, y, speed = rng.randrange(WIDTH), rng.randrange(15), rng.randrange(1, 4)
        put((x + frame // (speed + 1)) % WIDTH, (y + frame // speed) % 15,
            rng.choice(('.', '*', '+')), 'snow')

    put(2, 1, '✦', 'gold')
    put(44, 2, '☾', 'gold')
    put(3, 4, 'A WINTER NIGHT', 'sky')
    put(3, 5, 'under falling snow', 'sky')
    tower = [
        '          ✦          ',
        '         /|\\         ',
        '        / | \\        ',
        '       /_____\\       ',
        '       |     |       ',
        '      /=======\\      ',
        '      |  XII  |      ',
        '      | %s |      ' % now.strftime('%H:%M'),
        '      |   VI  |      ',
        '      |=======|      ',
        '      | ▯   ▯ |      ',
        '      |       |      ',
        '      |  ┌─┐  |      ',
        '      |  │ │  |      ',
        '    __|__│_│__|__    ',
    ]
    for y, line in enumerate(tower):
        # Paint the whole tower footprint over the falling snow.
        put(20, y, line, 'gold' if y in (0, 6, 7, 8) else 'stone')
    for x, y in ((3, 10), (10, 12), (46, 10), (53, 12)):
        put(x, y, '  /\\  ', 'pine')
        put(x, y + 1, ' /  \\ ', 'pine')
        put(x, y + 2, '/_❄__\\', 'pine')
        put(x, y + 3, '  ||  ', 'stone')
    put(0, 15, '~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~', 'snow')
    seconds = max(0, math.ceil(until_midnight(now).total_seconds()))
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    label = f'MIDNIGHT IN  {hours:02}:{minutes:02}:{seconds:02}'
    put((WIDTH - len(label)) // 2, 16, label, 'gold')
    put(19, 17, '✦  let it snow  ✦', 'light')

    lines = []
    for row in cells:
        current = None
        pieces = []
        for char, color in row:
            if color != current:
                pieces.append(COLORS[color])
                current = color
            pieces.append(char)
        lines.append(''.join(pieces).rstrip() + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(render(dt.datetime.now()))
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        frame = 0
        while True:
            sys.stdout.write('\033[H' + render(dt.datetime.now(), frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(0.2)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
