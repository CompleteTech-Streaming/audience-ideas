#!/usr/bin/env python3
"""A little snowy sidewalk concert for your terminal."""
import argparse
import random
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = '\x1b[0m'
COLORS = {'sky': '\x1b[38;5;153m', 'snow': '\x1b[38;5;231m',
          'building': '\x1b[38;5;60m', 'window': '\x1b[38;5;221m',
          'person': '\x1b[38;5;174m', 'coat': '\x1b[38;5;73m',
          'accordion': '\x1b[38;5;203m', 'gold': '\x1b[38;5;222m'}


def frame(tick=0):
    """Return a complete, coloured 60 by 18 picture."""
    cells = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH:
                    cells[y][x + i] = (char, color)

    # Distant buildings and their warm windows.
    for y in range(4, 15):
        put(0, y, '│' + ' ' * 14 + '│', 'building')
        put(45, y, '│' + ' ' * 13 + '│', 'building')
    put(0, 2, '  ❄  _/\\_  ❄', 'snow')
    put(47, 2, '❄  _/\\_  ❄', 'snow')
    put(0, 3, '┌──────────────┐', 'building')
    put(45, 3, '┌─────────────┐', 'building')
    for y in (6, 10):
        put(3, y, '┌──┐   ┌──┐', 'building')
        put(3, y + 1, '│▒▒│   │▒▒│', 'window')
        put(48, y, '┌──┐  ┌──┐', 'building')
        put(48, y + 1, '│▒▒│  │▒▒│', 'window')
    put(0, 15, '─' * WIDTH, 'snow')
    put(0, 16, '  ~     ·       ~        ·       ~       ·       ~', 'sky')
    put(0, 17, '     ·       ~        ·       ~       ·        ·', 'sky')

    # A small repeatable flurry moves through the open sky.
    rng = random.Random(58)
    for _ in range(38):
        x, y, speed = rng.randrange(WIDTH), rng.randrange(15), rng.randrange(1, 4)
        x = (x + (tick * speed // 3)) % WIDTH
        y = (y + tick * speed // 4) % 15
        if cells[y][x][0] == ' ':
            put(x, y, '·' if speed == 1 else '*', 'snow')

    put(19, 2, '♫   A WINTER TUNE   ♪', 'gold')
    put(27, 4, '  ___', 'person')
    put(27, 5, ' /___\\', 'coat')
    put(27, 6, ' (•‿•)', 'person')
    put(27, 7, ' /|~|\\', 'coat')
    put(23, 8, ' _/ ', 'person')
    put(34, 8, ' \\_', 'person')
    put(26, 8, '┌', 'accordion')
    put(27, 8, '▌' + ('╲╱╲╱' if tick % 8 < 4 else '││││') + '▐', 'accordion')
    put(33, 8, '┐', 'accordion')
    put(26, 9, '│▤' + ('╱╲╱╲' if tick % 8 < 4 else '││││') + '▐│', 'accordion')
    put(26, 10, '└──────┘', 'accordion')
    put(27, 11, ' /___\\', 'coat')
    put(27, 12, '  │ │', 'coat')
    put(27, 13, '  │ │', 'coat')
    put(27, 14, ' _┘ └_', 'person')
    put(37, 14, '╲___╱', 'gold')
    put(38, 13, '· ♪', 'gold')

    lines = []
    for row in cells:
        line, previous = '', None
        for char, color in row:
            if color != previous:
                line += COLORS[color]
                previous = color
            line += char
        lines.append(line + RESET)
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args(argv)
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write('\x1b[?25l\x1b[2J')
        tick = 0
        while True:
            sys.stdout.write('\x1b[H' + frame(tick))
            sys.stdout.flush()
            tick += 1
            time.sleep(0.16)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
