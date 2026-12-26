#!/usr/bin/env python3
"""A little winter crossing, drawn entirely with terminal characters."""
import argparse
import random
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = '\033[0m'
COLORS = {'sky': '\033[38;5;110m', 'snow': '\033[38;5;231m',
          'far': '\033[38;5;67m', 'bridge': '\033[38;5;180m',
          'train': '\033[38;5;174m', 'light': '\033[38;5;229m',
          'smoke': '\033[38;5;250m', 'water': '\033[38;5;74m'}


def picture(frame=0):
    """Return a complete, colourised picture; frame moves the snow and steam."""
    canvas = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color, opaque=False):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH and (opaque or char != ' '):
                    canvas[y][x + i] = (char, color)

    # Distant silhouettes and the river establish depth behind the crossing.
    put(0, 8, '   /\\       /\\       /\\      /\\       /\\       /\\', 'far')
    put(0, 9, ' /    \\ /\\/    \\ /\\/    \\ /\\  \\ /\\/    \\ /\\/    \\', 'far')
    for y in (15, 16, 17):
        put(0, y, ('  ~     ~        ~    ~       ~     ~       ~     ~    '), 'water')
    # Fixed snowflakes drift diagonally as the frames advance.
    rng = random.Random(22)
    for _ in range(105):
        x, y = rng.randrange(WIDTH), rng.randrange(15)
        put((x + frame + y // 3) % WIDTH, y, '*' if (x + y) % 7 == 0 else '.', 'snow')

    # The train is the foreground: chimney at the left, carriages trailing right.
    shift = (frame // 3) % 13
    drift = frame % 3
    put(10 + shift + drift, 1, '  .--.    .--.', 'smoke')
    put(7 + shift + drift, 2, ' (    )  (    )', 'smoke')
    put(10 + shift + drift, 3, "'--'  (  )--'", 'smoke')
    put(15 + shift, 4, "(  )", 'smoke')
    put(17 + shift, 5, '||       _________________', 'train', opaque=True)
    put(17 + shift, 6, '||  ____ |  []  []  []   |', 'train', opaque=True)
    put(14 + shift, 7, '__||_|_[]_| |______________|', 'train', opaque=True)
    put(11 + shift, 8, '/  _   _  \\|  _    _    _ |', 'train', opaque=True)
    put(10 + shift, 9, '<_o_O___O__o_>_O____O____O_|', 'train', opaque=True)
    put(10 + shift, 8, '*', 'light')
    put(0, 10, '============================================================', 'snow')
    put(0, 11, '|----------------------------------------------------------|', 'bridge')
    put(0, 12, '|\\      /|\\      /|\\      /|\\      /|\\      /|\\      /|', 'bridge')
    put(0, 13, '| \\    / | \\    / | \\    / | \\    / | \\    / | \\    / |', 'bridge')
    put(0, 14, '|__\\__/__|__\\__/__|__\\__/__|__\\__/__|__\\__/__|__\\__/__|', 'bridge')

    lines = []
    for row in canvas:
        line, current = [], None
        for char, color in row:
            if color != current:
                line.append(COLORS[color])
                current = color
            line.append(char)
        lines.append(''.join(line) + RESET)
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Watch a steam train cross a snowy bridge.')
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args(argv)
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        frame = 0
        while True:
            sys.stdout.write('\033[H' + picture(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(0.15)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
