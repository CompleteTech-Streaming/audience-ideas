#!/usr/bin/env python3
"""A little winter fountain, waking up one drop at a time."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = '\033[0m'
COLORS = {
    'night': '\033[38;5;60m', 'star': '\033[38;5;230m',
    'snow': '\033[38;5;255m', 'ice': '\033[38;5;159m',
    'water': '\033[38;5;81m', 'stone': '\033[38;5;146m',
    'warm': '\033[38;5;222m', 'muted': '\033[38;5;103m',
}


def frame(tick):
    """Return a colored 60 x 18 frame; tick advances through the thaw."""
    tick = max(0, tick)
    thaw = min(tick / 90, 1.0)
    cells = [[(' ', 'night') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH:
                    cells[y][x + i] = (char, color)

    put(3, 1, '✦', 'star')
    put(13, 3, '·', 'star')
    put(48, 2, '✧', 'star')
    put(55, 5, '·', 'star')
    put(39, 4, '☼' if thaw > .65 else '✦', 'warm' if thaw > .65 else 'star')
    put(20, 1, 'THE THAWING FOUNTAIN', 'snow')
    put(19, 2, 'a little winter magic', 'muted')

    # The spray gradually replaces the hanging icicles.
    if thaw < .35:
        put(27, 4, '✧', 'ice')
        put(25, 5, '╱│╲', 'ice')
        put(23, 6, '╱  │  ╲', 'ice')
        put(22, 7, '❄  │  ❄', 'ice')
    else:
        phase = tick % 4
        put(27, 4, '│', 'water')
        put(25, 5, '╭─┴─╮', 'water')
        put(23, 6, ('·' if phase % 2 else '○') + '  │  ' + ('·' if phase % 2 else '○'), 'water')
        put(22, 7, '·   │   ·' if phase < 2 else '  · │ ·', 'water')

    put(20, 8, '╲____◉____╱', 'stone')
    put(21, 9, '╲_______╱', 'stone')
    put(25, 10, '│   │', 'stone')
    put(25, 11, '│   │', 'stone')
    if thaw >= .35:
        put(20, 10, '┊', 'water')
        put(30, 10, '┊', 'water')
        put(20, 11, '·' if tick % 2 else '┊', 'water')
        put(30, 11, '┊' if tick % 2 else '·', 'water')
    if thaw < .75:
        put(20, 9, '▼', 'ice')
        put(30, 9, '▼', 'ice')
    put(15, 12, '╲_____________________╱', 'stone')
    if thaw < .65:
        put(16, 12, '❄───❄─────❄───❄─────❄', 'ice')
    else:
        put(16, 12, '≈ ~ ≈ ~ ≈ ~ ≈ ~ ≈ ~ ≈' if tick % 2 else '~ ≈ ~ ≈ ~ ≈ ~ ≈ ~ ≈ ~', 'water')
    put(17, 13, '╲___________________╱', 'stone')
    put(23, 14, '└─────────┘', 'stone')
    put(5, 15, '☼' if thaw > .8 else '❄', 'warm' if thaw > .8 else 'ice')
    put(8, 15, '____', 'snow')
    put(39, 15, '____', 'snow')
    put(47, 15, '✿' if thaw > .8 else '❄', 'warm' if thaw > .8 else 'ice')
    put(0, 16, '─' * WIDTH, 'snow')
    message = ('The fountain sleeps beneath the frost.' if thaw < .35 else
               'The ice is melting, drop by drop...' if thaw < .8 else
               'The fountain flows again. Welcome, spring!')
    put((WIDTH - len(message)) // 2, 17, message, 'warm' if thaw >= .8 else 'muted')

    lines = []
    for row in cells:
        line = ''
        current = None
        for char, color in row:
            if color != current:
                line += COLORS[color]
                current = color
            line += char
        lines.append(line + RESET)
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print the finished fountain')
    args = parser.parse_args(argv)
    if args.once:
        print(frame(100))
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        tick = 0
        while True:
            sys.stdout.write('\033[H' + frame(tick))
            sys.stdout.flush()
            tick += 1
            time.sleep(.12)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
