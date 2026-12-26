#!/usr/bin/env python3
"""A tiny toy sack with places to be."""
import argparse
import sys
import time

WIDTH, HEIGHT = 58, 18
RESET = "\033[0m"
COLORS = {"wall": "\033[38;5;180m", "trim": "\033[38;5;130m",
          "snow": "\033[38;5;195m", "gold": "\033[38;5;220m",
          "red": "\033[38;5;167m", "green": "\033[38;5;114m",
          "floor": "\033[38;5;137m", "dim": "\033[38;5;244m"}


class Canvas:
    def __init__(self):
        self.cells = [[(' ', 'wall') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(self, x, y, text, color='wall'):
        for i, char in enumerate(text):
            if 0 <= x + i < WIDTH and 0 <= y < HEIGHT:
                self.cells[y][x + i] = (char, color)

    def render(self):
        lines = []
        for row in self.cells:
            parts, previous = [], None
            for char, color in row:
                if color != previous:
                    parts.append(COLORS[color])
                    previous = color
                parts.append(char)
            lines.append(''.join(parts).rstrip() + RESET)
        return '\n'.join(lines)


def frame(tick=0):
    """Draw one frame; the sack travels back and forth in little hops."""
    c = Canvas()
    c.put(2, 0, 'THE LITTLE SACK EXPRESS', 'gold')
    c.put(39, 0, '*  ~  *', 'gold')
    c.put(0, 1, '  .----------------------------------------------------.', 'trim')
    for y in range(2, 15):
        c.put(2, y, '|', 'trim')
        c.put(55, y, '|', 'trim')
    c.put(6, 3, '.--------.', 'trim')
    c.put(6, 4, '| *  .  *|', 'snow')
    c.put(6, 5, '|  . *   |', 'snow')
    c.put(6, 6, '|___/\\__|', 'snow')
    c.put(8, 7, 'winter', 'dim')
    c.put(42, 3, '  *', 'gold')
    c.put(42, 4, ' /_\\', 'green')
    c.put(42, 5, '/___\\', 'green')
    c.put(42, 6, '  |', 'trim')
    c.put(39, 7, 'on the shelf', 'dim')
    c.put(37, 8, '===============', 'trim')
    c.put(3, 14, '____________________________________________________', 'trim')
    c.put(3, 15, '  /     /     /     /     /     /     /     /', 'floor')
    c.put(3, 16, '/_____/_____/_____/_____/_____/_____/_____/_________', 'floor')
    c.put(3, 17, '  a room full of wonder       Ctrl+C to tuck in', 'dim')

    # A triangular path keeps the sack entirely inside the room.
    step = tick % 64
    x = 5 + (step if step <= 32 else 64 - step)
    lift = (0, 1, 2, 1)[tick % 4]
    y = 7 - lift
    c.put(x + 2, y,     'o o *  +', 'gold')
    c.put(x + 2, y + 1, '(o) | [ ]', 'green')
    c.put(x + 1, y + 2, '  \\ | /', 'gold')
    c.put(x + 1, y + 3, ' .-\\|/-.', 'red')
    c.put(x + 1, y + 4, '/  ^ ^  \\', 'red')
    c.put(x + 1, y + 5, '|   w   |', 'red')
    c.put(x + 1, y + 6, "'--___--'", 'red')
    if lift:
        c.put(x + 3, 13, '. . .', 'dim')
    return c.render()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one picture and exit')
    args = parser.parse_args()
    if args.once:
        print(frame(10))
        return
    try:
        sys.stdout.write('\033[?1049h\033[?25l\033[2J')
        tick = 0
        while True:
            sys.stdout.write('\033[H' + frame(tick))
            sys.stdout.flush()
            tick += 1
            time.sleep(0.14)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\033[?1049l')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
