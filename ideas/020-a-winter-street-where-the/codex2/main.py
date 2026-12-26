#!/usr/bin/env python3
"""A quiet winter street, lit one lamp at a time."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = '\033[0m'
COLORS = {
    'sky': '\033[38;5;110m', 'star': '\033[38;5;230m',
    'snow': '\033[38;5;195m', 'house': '\033[38;5;103m',
    'roof': '\033[38;5;153m', 'window': '\033[38;5;222m',
    'pole': '\033[38;5;145m', 'lit': '\033[38;5;220m',
    'dim': '\033[38;5;60m', 'road': '\033[38;5;109m',
}


class Canvas:
    def __init__(self):
        self.cells = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(self, x, y, text, color):
        if 0 <= y < HEIGHT:
            for offset, char in enumerate(text):
                if 0 <= x + offset < WIDTH:
                    self.cells[y][x + offset] = (char, color)

    def render(self):
        lines = []
        for row in self.cells:
            line, previous = '', None
            for char, color in row:
                if color != previous:
                    line += COLORS[color]
                    previous = color
                line += char
            lines.append(line.rstrip() + RESET)
        return '\n'.join(lines)


def picture(lamps=3, tick=0):
    """Return one frame; lamps is the number of illuminated streetlights."""
    c = Canvas()
    c.put(2, 0, '✦', 'star')
    c.put(43, 0, '☾', 'star')
    c.put(9, 1, 'A  Q U I E T  W I N T E R  E V E N I N G', 'snow')
    for x, y in [(5, 3), (17, 4), (30, 2), (38, 4), (54, 3), (24, 6), (49, 5)]:
        c.put((x + tick % 3) % WIDTH, y, '·', 'snow')
    c.put(1, 7, '       /\\             /\\              /\\', 'roof')
    c.put(1, 8, '  /\\  /  \\     /\\    /  \\      /\\    /  \\', 'roof')
    c.put(1, 9, ' /  \\/____\\   /  \\  /____\\    /  \\  /____\\', 'roof')
    c.put(1, 10, '| [] | [] |  | [] || [] |    | [] || [] |', 'house')
    c.put(1, 11, '|    |    |  |    ||    |    |    ||    |', 'house')
    c.put(1, 12, '|_[]_|_[]_|  |_[]_||_[]_|    |_[]_||_[]_|', 'house')
    for x, char in enumerate('| [] | [] |  | [] || [] |    | [] || [] |', 1):
        if char in '[]':
            c.put(x, 10, char, 'window')
    c.put(53, 9, ' /\\', 'roof')
    c.put(53, 10, '/❄ \\', 'snow')
    c.put(52, 11, '/_❄__\\', 'roof')
    c.put(55, 12, '│', 'house')
    c.put(0, 13, '❄' + '─' * 58 + '❄', 'snow')
    c.put(0, 14, ' ' * 5 + '·' * 50, 'road')
    c.put(0, 16, '  ~       ~          ~       ~          ~       ~', 'snow')
    for i, x in enumerate((13, 29, 47)):
        on = i < lamps
        if on:
            c.put(x - 2, 5, '╲', 'lit')
            c.put(x + 2, 5, '╱', 'lit')
            c.put(x - 3, 6, '·', 'lit')
            c.put(x + 3, 6, '·', 'lit')
        c.put(x - 1, 5, '┌─┐', 'pole')
        c.put(x - 1, 6, '│◆│' if on else '│·│', 'lit' if on else 'dim')
        c.put(x - 1, 7, '└┬┘', 'pole')
        for y in range(8, 14):
            c.put(x, y, '│', 'pole')
        c.put(x - 1, 14, '─┴─', 'pole')
    c.put(17, 17, 'the lights come home', 'snow')
    return c.render()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print the fully lit street and exit')
    args = parser.parse_args()
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        start = time.monotonic()
        while True:
            elapsed = time.monotonic() - start
            # Hold the completed street before starting the sequence again.
            phase = elapsed % 11
            lamps = min(3, int(phase // 1.5))
            sys.stdout.write('\033[H' + picture(lamps, int(elapsed * 2)) + '\033[J')
            sys.stdout.flush()
            time.sleep(0.25)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
