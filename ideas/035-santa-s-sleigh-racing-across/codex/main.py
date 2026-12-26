#!/usr/bin/env python3
"""A tiny Christmas Eve flight, drawn with ANSI terminal colours."""
import argparse
import sys
import time

WIDTH, HEIGHT = 59, 17
RESET = '\x1b[0m'
COLORS = {'sky': '\x1b[38;5;110m', 'star': '\x1b[38;5;229m',
          'moon': '\x1b[38;5;230m', 'snow': '\x1b[38;5;195m',
          'city': '\x1b[38;5;67m', 'window': '\x1b[38;5;221m',
          'sleigh': '\x1b[38;5;203m', 'deer': '\x1b[38;5;180m',
          'gold': '\x1b[38;5;220m'}


class Canvas:
    def __init__(self):
        self.cells = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def text(self, x, y, text, color):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH and char != ' ':
                    self.cells[y][x + i] = (char, color)

    def render(self):
        lines = []
        for row in self.cells:
            line, current = '', None
            for char, color in row:
                if color != current:
                    line += COLORS[color]
                    current = color
                line += char
            lines.append(line.rstrip() + RESET)
        return '\n'.join(lines)


def frame(tick=0):
    c = Canvas()
    for x, y in [(2, 1), (10, 3), (18, 1), (27, 2), (36, 1),
                 (48, 2), (56, 1), (4, 6), (21, 5), (54, 6)]:
        c.text(x, y, '+' if (tick + x) % 4 == 0 else '.', 'star')
    c.text(44, 3, ' _..._', 'moon')
    c.text(44, 4, '.     .', 'moon')
    c.text(44, 5, "'._ _.'", 'moon')
    # A continuous row of buildings, with snowy rooflines and warm windows.
    buildings = [(0, 12, 9), (9, 10, 8), (17, 11, 10), (27, 10, 8),
                 (35, 12, 7), (42, 10, 9), (51, 11, 8)]
    for left, top, width in buildings:
        c.text(left, top, '_' * width, 'snow')
        for y in range(top + 1, 16):
            c.text(left, y, '|' + ' ' * (width - 2) + '|', 'city')
            for x in range(left + 2, left + width - 1, 3):
                if (x + y * 2) % 5 != 0:
                    c.text(x, y, 'o' if y % 2 else ':', 'window')
    c.text(0, 16, '~' * WIDTH, 'snow')
    # The whole team passes through the edges, then returns for another lap.
    x = ((tick * 2 + 43) % (WIDTH + 35)) - 34
    c.text(x, 5, '  *  .      _===_', 'star')
    c.text(x, 6, '     .     (  o  )       /' + chr(92) + ' /' + chr(92), 'sleigh')
    c.text(x, 7, "  *     .  /|_~_|\\____ ( o.o)", 'sleigh')
    c.text(x, 8, "      .   /________/  ~~ /|_|\\", 'gold')
    c.text(x, 9, "           '------'      /   " + chr(92), 'deer')
    return c.render()


def main(argv=None):
    parser = argparse.ArgumentParser(description='Watch Santa race across the skyline.')
    parser.add_argument('--once', action='store_true', help='print one still picture and exit')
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
            time.sleep(0.12)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
