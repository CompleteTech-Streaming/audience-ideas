"""A little winter harbour, rendered entirely with terminal characters."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = '\x1b[0m'
COLORS = {'sky': 34, 'star': 97, 'moon': 93, 'snow': 97, 'ice': 36,
          'dark': 34, 'wood': 33, 'red': 31, 'green': 32, 'pink': 95}
LIGHTS = ('moon', 'red', 'green', 'pink')


def frame(tick=0):
    """Build a fixed-size frame; tick changes the festive lights."""
    cells = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH:
                    cells[y][x + i] = (char, color)

    def lights(points):
        for i, (x, y) in enumerate(points):
            put(x, y, '●' if (tick + i) % 3 else '✦', LIGHTS[(tick + i) % len(LIGHTS)])

    for x, y in [(3, 1), (12, 3), (19, 1), (29, 3), (37, 1), (47, 3), (57, 1), (53, 5), (7, 5)]:
        put(x, y, '✧' if (x + tick) % 3 else '·', 'star')
    put(24, 1, '☾', 'moon')
    put(1, 6, '       /\\        /\\       /\\       /\\       /\\', 'dark')
    put(0, 7, '______/  \\______/  \\_____/  \\_____/  \\_____/  \\____________', 'snow')
    put(15, 0, 'F R O S T   H A R B O U R', 'ice')
    put(0, 8, '❄                                                    ❄', 'ice')
    # Masts, rigging and hulls sit in front of the distant snowy shore.
    put(14, 4, '│', 'wood')
    put(13, 5, '/│\\', 'wood')
    put(12, 6, '/ │ \\', 'wood')
    put(11, 7, '/  │  \\', 'wood')
    put(8, 9, '\\_____________/', 'wood')
    put(10, 10, '\\___________/', 'red')
    put(39, 4, '│', 'wood')
    put(38, 5, '/│\\', 'wood')
    put(37, 6, '/ │ \\', 'wood')
    put(36, 7, '/  │  \\', 'wood')
    put(33, 9, '\\_______________/', 'wood')
    put(35, 10, '\\_____________/', 'green')
    put(10, 8, '/   │   ' + chr(92), 'wood')
    put(35, 8, '/   │   ' + chr(92), 'wood')
    lights([(10, 8), (18, 8), (35, 8), (43, 8), (14, 4), (13, 5), (12, 6), (11, 7), (15, 5), (16, 6), (17, 7),
            (10, 9), (13, 9), (16, 9), (19, 9), (39, 4), (38, 5), (37, 6),
            (36, 7), (40, 5), (41, 6), (42, 7), (35, 9), (38, 9), (41, 9), (44, 9), (47, 9)])
    put(0, 11, '════════════════════════════════════════════════════════════', 'ice')
    put(3, 12, '  ·    __/\\__       ·       __/\\__      ·', 'ice')
    put(0, 13, '______/      \\_____________/      \\_________________________', 'snow')
    put(7, 14, '╲     ╱       ✧        ╲      ╱       ·', 'ice')
    put(1, 15, '  ╲__╱    ·         ╲___╱       ╲___╱', 'ice')
    put(0, 17, '   ✧  a quiet night on the ice  ✧', 'star')
    lines = []
    for row in cells:
        line, current = '', None
        for char, color in row:
            if color != current:
                line += f'\x1b[{COLORS[color]}m'
                current = color
            line += char
        lines.append(line + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description='A frozen harbour sparkling at night.')
    parser.add_argument('--once', action='store_true', help='print a single picture')
    args = parser.parse_args()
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
            time.sleep(0.6)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
