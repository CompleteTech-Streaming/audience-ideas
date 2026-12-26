#!/usr/bin/env python3
"""A tiny post office, busy sorting parcels on a conveyor."""
import argparse
import sys
import time

WIDTH, HEIGHT = 58, 17
RESET = '\033[0m'
COLORS = {
    'wall': '\033[38;5;180m', 'dim': '\033[38;5;102m',
    'gold': '\033[38;5;221m', 'red': '\033[38;5;174m',
    'green': '\033[38;5;108m', 'blue': '\033[38;5;110m',
    'white': '\033[38;5;230m',
}


class Canvas:
    def __init__(self):
        self.cells = [[(' ', 'wall') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(self, x, y, text, color='wall', clip=None):
        if not 0 <= y < HEIGHT:
            return
        for offset, char in enumerate(text):
            column = x + offset
            if 0 <= column < WIDTH and (clip is None or clip[0] <= column < clip[1]):
                self.cells[y][column] = (char, color)

    def render(self):
        lines = []
        for row in self.cells:
            line, active = '', None
            for char, color in row:
                if color != active:
                    line += COLORS[color]
                    active = color
                line += char
            lines.append(line.rstrip() + RESET)
        return '\n'.join(lines)


def picture(frame=0):
    c = Canvas()
    c.put(1, 0, '╭──────────────────────────────────────────────────────╮', 'wall')
    c.put(1, 1, '│  ✦  THE LITTLE POST OFFICE              SORTING ROOM │', 'gold')
    c.put(1, 2, '├──────────────────────────────────────────────────────┤', 'wall')
    c.put(1, 3, '│', 'wall'); c.put(56, 3, '│', 'wall')
    c.put(4, 3, 'OUTGOING PARCELS', 'white')
    c.put(36, 3, '✦  DELIVERING JOY', 'gold')
    c.put(1, 4, '│', 'wall'); c.put(56, 4, '│', 'wall')
    c.put(4, 4, 'Every parcel has a journey.', 'dim')
    c.put(1, 5, '│', 'wall'); c.put(56, 5, '│', 'wall')
    c.put(5, 5, '┌────────┐', 'blue'); c.put(40, 5, '┌───────────┐', 'green')
    c.put(1, 6, '│', 'wall'); c.put(56, 6, '│', 'wall')
    c.put(5, 6, '│  POST  │', 'blue'); c.put(40, 6, '│  SORTING  │', 'green')
    c.put(1, 7, '│', 'wall'); c.put(56, 7, '│', 'wall')
    c.put(5, 7, '└────────┘', 'blue'); c.put(40, 7, '└───────────┘', 'green')
    for y in range(8, 14):
        c.put(1, y, '│'); c.put(56, y, '│')
    c.put(17, 8, '·  ✧  ·', 'gold'); c.put(33, 8, '·  ✧  ·', 'gold')
    # Parcels enter and leave through the edges of the belt.
    for start, color, label in [(5, 'red', '♥'), (23, 'gold', '✦'), (41, 'blue', '●')]:
        x = 3 + ((start - 3 + frame) % 57) - 6
        for y, line in enumerate(('┌──┬──┐', '│  '+label+'  │', '└─────┘'), 9):
            c.put(x, y, line, color, clip=(4, 54))
    c.put(3, 12, '╔' + '═' * 50 + '╗', 'white')
    rollers = ''.join('●' if (i + frame) % 6 == 0 else '─' for i in range(50))
    c.put(3, 13, '╚' + rollers + '╝', 'dim')
    c.put(1, 14, '│', 'wall'); c.put(56, 14, '│', 'wall')
    c.put(7, 14, '╨', 'dim'); c.put(49, 14, '╨', 'dim')
    c.put(1, 15, '│  NEXT STOP: SOMEWHERE WONDERFUL          → → →       │', 'green')
    c.put(1, 16, '╰──────────────────────────────────────────────────────╯', 'wall')
    return c.render()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(picture(6))
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        frame = 0
        while True:
            sys.stdout.write('\033[H' + picture(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(0.18)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
