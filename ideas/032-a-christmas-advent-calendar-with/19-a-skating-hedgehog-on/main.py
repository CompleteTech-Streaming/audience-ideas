#!/usr/bin/env python3
"""A little winter skate, drawn with ANSI colours."""
import argparse
import sys
import time

WIDTH, HEIGHT = 58, 17
RESET = '\033[0m'
COLORS = {'sky': '\033[38;5;153m', 'snow': '\033[38;5;255m',
          'ice': '\033[38;5;117m', 'tree': '\033[38;5;108m',
          'gold': '\033[38;5;229m', 'body': '\033[38;5;180m',
          'scarf': '\033[38;5;203m'}


def render(frame=0):
    """Return one complete frame; frame may be any non-negative integer."""
    canvas = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color, opaque=False):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH and (opaque or char != ' '):
                    canvas[y][x + i] = (char, color)

    put(2, 0, '19  *  A LITTLE WINTER SKATE  *', 'gold')
    put(44, 1, ' .-^. ', 'gold')
    put(44, 2, '( moon)', 'gold')
    put(44, 3, ' `---\'', 'gold')
    for x, y in [(5, 2), (17, 3), (32, 1), (39, 4), (23, 5), (55, 5), (9, 5)]:
        put(x, y, '*' if (frame + x) % 4 else '+', 'snow')
    for x in (3, 49):
        put(x + 2, 5, '/\\', 'tree')
        put(x + 1, 6, '/  \\', 'tree')
        put(x, 7, '/_/\\_\\', 'tree')
        put(x + 2, 8, '||', 'body')
    put(0, 9, '____/~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~\\____', 'snow')
    put(2, 10, '  /                                                \\', 'ice')
    put(2, 14, '  \\_______________________________________________/', 'ice')
    put(0, 15, '       ~  ~   frozen pond   ~  ~', 'ice')
    put(10, 16, 'glide, little friend, glide!', 'snow')
    for x, y in [(8, 12), (17, 13), (37, 11), (47, 13)]:
        put(x, y, '  .  ' if (frame + x) % 2 else ' -- ', 'ice')

    # The skater travels back and forth without turning the face away.
    phase = frame % 32
    x = 17 + (phase if phase <= 16 else 32 - phase)
    put(x, 7, '  /\\/\\/\\', 'body', True)
    put(x, 8, ' /       \\__', 'body', True)
    put(x, 9, '(   o    .  >', 'body', True)
    put(x, 10, ' \\______/--\'', 'body', True)
    put(x + 3, 10, '==', 'scarf')
    put(x + 4, 11, '|  |', 'body')
    put(x + 3, 12, "'--'--", 'snow')

    lines = []
    for row in canvas:
        line, active = '', None
        for char, color in row:
            if color != active:
                line += COLORS[color]
                active = color
            line += char
        lines.append(line.rstrip() + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(render())
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        frame = 0
        while True:
            sys.stdout.write('\033[H' + render(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(0.16)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
