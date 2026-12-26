"""A little winter journey, drawn with ANSI colours."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = '\033[0m'
COLORS = {'sky': '\033[38;5;153m', 'star': '\033[38;5;230m',
          'tree': '\033[38;5;114m', 'snow': '\033[38;5;255m',
          'wood': '\033[38;5;180m', 'dog': '\033[38;5;252m',
          'dark': '\033[38;5;240m', 'red': '\033[38;5;203m'}


def frame(tick=0):
    """Return a complete picture, clipping every drawing to the canvas."""
    canvas = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH and char != ' ':
                    canvas[y][x + i] = (char, color)

    for x, y in [(4, 2), (15, 1), (28, 3), (39, 1), (53, 3)]:
        put(x, y, '✦' if x % 2 else '·', 'star')
    put(46, 0, '☾', 'star')
    # Wrap the forest so that the team seems to travel through the snow.
    for base in (3, 21, 39, 57, 75):
        x = (base - tick) % 72 - 8
        for y, line in enumerate(('   /\\', '  /  \\', ' / /\\ \\', '/_/__\\_\\', '   ||'), 5):
            put(x, y, line, 'tree')
        put(x + 1, 8, '❄', 'snow')
    put(0, 14, '____________________________________________________________', 'snow')
    put(0, 17, '  ·       ✧          ·          ✧          ·         ✧', 'sky')

    # Keep the foreground team clear against the forest.
    for y in range(9, 14):
        for x in range(2, 37):
            canvas[y][x] = (' ', 'sky')

    # Sled, harness and a very eager husky, all travelling to the right.
    put(5, 10, '  ___', 'red')
    put(5, 11, ' /___\\', 'red')
    put(3, 12, ' |_____|', 'wood')
    put(2, 13, '  \\___/________________', 'wood')
    put(2, 14, '  /____________________/', 'wood')
    put(14, 12, '──────────────', 'wood')
    put(29, 9, ' /\\_/\\', 'dark')
    put(28, 10, '(  •ᴥ•)', 'dog')
    put(24, 11, ' /|____|\\', 'dog')
    put(22, 11, '❄', 'snow')
    put(24, 12, '  /    \\', 'dark')
    put(24, 13, ' /_    _\\', 'dark')
    put(37, 11, '✧', 'star')
    put(39, 15, 'MUSH!  ❄', 'sky')

    lines = []
    for row in canvas:
        parts, current = [], None
        for char, color in row:
            if color != current:
                parts.append(COLORS[color])
                current = color
            parts.append(char)
        lines.append(''.join(parts).rstrip() + RESET)
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one picture and exit')
    args = parser.parse_args(argv)
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        tick = 0
        while True:
            sys.stdout.write('\033[H' + frame(tick))
            sys.stdout.flush()
            tick += 1
            time.sleep(0.18)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
