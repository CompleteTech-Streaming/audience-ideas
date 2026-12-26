#!/usr/bin/env python3
"""A tiny snowplough at work, drawn with ANSI terminal colours."""
import argparse
import random
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = '\033[0m'
SKY = '\033[38;5;153m'
SNOW = '\033[38;5;255m'
DIM = '\033[38;5;109m'
ROAD = '\033[38;5;240m'
TRUCK = '\033[38;5;214m'
LIGHT = '\033[38;5;226m'


class Scene:
    def __init__(self, seed=None):
        self.random = random.Random(seed)
        self.tick = 0
        self.plough = 20
        self.flakes = [(self.random.randrange(WIDTH), self.random.randrange(2, 13))
                       for _ in range(34)]
        self.snow = [0 if x <= self.plough else self.random.randrange(1, 4)
                     for x in range(WIDTH)]

    def step(self):
        self.tick += 1
        self.plough = (self.plough + 1) % (WIDTH + 16)
        falling = []
        for x, y in self.flakes:
            y += 1
            if y >= 14:
                self.snow[x] = min(3, self.snow[x] + 1)
            else:
                falling.append(((x + self.random.choice((-1, 0, 0, 1))) % WIDTH, y))
        falling.extend((self.random.randrange(WIDTH), 2) for _ in range(4))
        self.flakes = falling
        for x in range(max(0, self.plough - 13), min(WIDTH, self.plough + 1)):
            self.snow[x] = 0

    def render(self):
        cells = [[(' ', SKY) for _ in range(WIDTH)] for _ in range(HEIGHT)]

        def put(x, y, text, colour):
            if 0 <= y < HEIGHT:
                for i, char in enumerate(text):
                    if 0 <= x + i < WIDTH:
                        cells[y][x + i] = (char, colour)

        put(2, 0, 'SNOW DUTY', SNOW)
        put(40, 0, 'let it snow  *', SKY)
        put(0, 1, '─' * WIDTH, DIM)
        put(3, 5, '    ▲        ▲           ▲        ▲', DIM)
        put(3, 6, '   ▲▲▲   ▲  ▲▲▲    ▲    ▲▲▲  ▲   ▲▲▲', DIM)
        put(3, 7, '  ▲▲▲▲▲ ▲▲▲▲▲▲▲▲  ▲▲▲  ▲▲▲▲▲▲▲▲▲ ▲▲▲▲▲', DIM)
        put(0, 8, '─' * WIDTH, DIM)
        for x, y in self.flakes:
            put(x, y, '*' if (x + y) % 3 == 0 else '·', SNOW)
        for x, depth in enumerate(self.snow):
            if depth:
                put(x, 14, '▁▃▅'[depth - 1], SNOW)
        put(0, 15, '━' * WIDTH, ROAD)
        put(0, 16, '     - - - - - - - - - - - - - - - - - - - - - - - -', DIM)
        put(2, 17, 'CLEARING THE WAY', SKY)
        put(45, 17, '❄  ❄  ❄', SNOW)
        x = self.plough
        put(x - 12, 11, '  ____', TRUCK)
        put(x - 12, 12, ' | [] \\___', TRUCK)
        put(x - 12, 13, '_|________|', TRUCK)
        put(x - 12, 14, '  O      O  \\_', TRUCK)
        put(x - 2, 13, '•', LIGHT)
        # Coalesce runs of colour to keep the output compact.
        lines = []
        for row in cells:
            line, previous = '', None
            for char, colour in row:
                if colour != previous:
                    line += colour
                    previous = colour
                line += char
            lines.append(line.rstrip() + RESET)
        return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one snowy scene')
    args = parser.parse_args(argv)
    scene = Scene(seed=46 if args.once else None)
    if args.once:
        print(scene.render())
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        while True:
            sys.stdout.write('\033[H' + scene.render())
            sys.stdout.flush()
            time.sleep(0.15)
            scene.step()
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
