#!/usr/bin/env python3
"""A little winter flight, drawn using only terminal escape sequences."""
import argparse
import math
import sys
import time

WIDTH, HEIGHT = 60, 22
RESET = '\x1b[0m'
COLORS = {
    'sky': '\x1b[38;5;117m', 'snow': '\x1b[38;5;195m',
    'red': '\x1b[38;5;210m', 'cream': '\x1b[38;5;230m',
    'gold': '\x1b[38;5;221m', 'dark': '\x1b[38;5;60m',
    'white': '\x1b[38;5;255m', 'orange': '\x1b[38;5;214m',
    'house': '\x1b[38;5;110m', 'roof': '\x1b[38;5;153m',
    'dim': '\x1b[38;5;67m',
}


class Canvas:
    def __init__(self):
        self.cells = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(self, x, y, text, color='sky'):
        for dx, char in enumerate(text):
            if 0 <= x + dx < WIDTH and 0 <= y < HEIGHT and char != ' ':
                self.cells[y][x + dx] = (char, color)

    def render(self):
        lines = []
        for row in self.cells:
            line, previous = [], None
            for char, color in row:
                if color != previous:
                    line.append(COLORS[color])
                    previous = color
                line.append(char)
            lines.append(''.join(line).rstrip() + RESET)
        return '\n'.join(lines)


def picture(frame=0):
    c = Canvas()
    # Snowflakes are deterministic, but fall at different speeds.
    for i in range(30):
        x = (i * 19 + 3 + (frame // 5 if i % 3 == 0 else 0)) % WIDTH
        y = (i * 7 + 1 + frame * (1 + i % 2) // 3) % 17
        c.put(x, y, '·' if i % 3 else '*', 'snow')

    c.put(3, 1, '✦', 'cream')
    c.put(51, 2, '☾', 'cream')
    c.put(3, 10, 'a little winter flight', 'dim')
    drift = round(2 * math.sin(frame / 8))
    x = 24 + drift
    # Keep falling snow behind the envelope and its passenger.
    for y in range(16):
        for col in range(x + 2, x + 22):
            c.cells[y][col] = (' ', 'sky')
    balloon = [
        ('      .-=======-.', 'gold'),
        ('    .\'  /  |  \\  `.', 'cream'),
        ('   /   /   |   \\   \\', 'red'),
        ('  /   /    |    \\   \\', 'cream'),
        ('  |  |     |     |  |', 'red'),
        ('  \\  \\    |    /  /', 'cream'),
        ('   \\  \\   |   /  /', 'red'),
        ('    `._\\__|__/_.\'', 'gold'),
        ('       \\  |  /', 'cream'),
        ('        \\ | /', 'cream'),
    ]
    for y, (line, color) in enumerate(balloon):
        c.put(x, y, line, color)
    # The passenger peeks over the rim of the basket.
    c.put(x + 8, 10, '.--.', 'dark')
    c.put(x + 7, 11, '(•v• )', 'white')
    c.put(x + 9, 11, 'v', 'orange')
    c.put(x + 6, 12, '/|  |\\', 'dark')
    c.put(x + 6, 13, '+----+', 'gold')
    c.put(x + 6, 14, '\\====/', 'orange')
    c.put(x + 7, 15, '`--\'', 'gold')

    # Snow-covered rooftops, warmly lit windows, and a rolling snowbank.
    c.put(2, 16, '   /\\        /\\              /\\       /\\', 'roof')
    c.put(2, 17, '  /__\\  /\\ /__\\    /\\     /__\\ /\\ /__\\', 'snow')
    c.put(2, 18, '  |  | /__\\|  |   /__\\    |  |/__\\|  |', 'house')
    c.put(2, 19, '  |__| |  | |__|   |  |     |__||  | |__|', 'house')
    for j, (wx, wy) in enumerate([(5,18), (9,19), (15,18), (22,19), (32,18), (36,19), (42,18)]):
        c.put(wx, wy, '▣', 'gold' if (frame // 6 + j) % 5 else 'dim')
    c.put(0, 20, ' ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~', 'snow')
    c.put(0, 21, '     ✧              SWEET DREAMS, LITTLE VILLAGE      ✧', 'cream')
    return c.render()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write('\x1b[?25l\x1b[2J')
        frame = 0
        while True:
            sys.stdout.write('\x1b[H' + picture(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(0.15)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
