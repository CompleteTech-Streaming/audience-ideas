"""A little winter railway, drawn with ANSI terminal colours."""
import argparse
import random
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\x1b[0m"
COLORS = {"snow": "\x1b[97m", "dim": "\x1b[90m", "ice": "\x1b[96m",
          "bridge": "\x1b[38;5;110m", "train": "\x1b[38;5;203m",
          "gold": "\x1b[93m", "smoke": "\x1b[37m"}


def frame(tick=0):
    """Return a complete, coloured frame; tick controls movement."""
    grid = [[(' ', 'snow') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH:
                    grid[y][x + i] = (char, color)

    # A repeatable blizzard moves diagonally across the sky and valley.
    rng = random.Random(22)
    for _ in range(100):
        x, y = rng.randrange(WIDTH), rng.randrange(HEIGHT - 1)
        put((x + tick * (1 + y % 2)) % WIDTH, (y + tick // 3) % 17,
            '*' if y % 4 == 0 else ('·' if y % 3 else '❄'), 'snow')

    put(2, 1, 'THE WINTER EXPRESS', 'ice')
    put(2, 2, '------------------', 'dim')
    put(45, 3, ' /\u005c', 'dim')
    put(43, 4, ' /  \\   /\\', 'dim')
    put(41, 5, '/    \\ /  \\', 'dim')
    put(0, 12, '    /\\                         /\\', 'dim')
    put(0, 13, '   /  \\     /\\              /  \\    /\\', 'dim')
    put(0, 14, '  /    \\   /  \\            /    \\  /  \\', 'dim')
    put(0, 15, ' /      \\ /    \\          /      \\/    \\', 'dim')
    put(0, 16, '~~~~~~~~~~~~~  FROZEN RIVER  ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~', 'ice')
    put(0, 17, '  ~     ~          ~       ~        ~       ~       ~', 'dim')

    # Train travels across the span; parts naturally clip at the edges.
    x = 8 + (tick % 36)
    put(x + 23, 3, '  (  )', 'smoke')
    put(x + 21, 4, '(  )', 'smoke')
    put(x + 23, 5, ' )', 'smoke')
    put(x, 6, '  __________________       |~', 'train')
    put(x, 7, ' |  []   []   []   |    ___|__', 'train')
    put(x, 8, ' |_________________|___/      \\__', 'train')
    put(x, 9, '   O---O       O---O    O--O--O  >', 'gold')
    put(0, 10, '============================================================', 'snow')
    put(0, 11, '|\\    /|\\    /|\\    /|\\    /|\\    /|\\    /|\\    /|\\  /|', 'bridge')
    put(0, 12, '| \\  / | \\  / | \\  / | \\  / | \\  / | \\  / | \\  / | \\/ |', 'bridge')
    put(0, 13, '|  \\/  |  \\/  |  \\/  |  \\/  |  \\/  |  \\/  |  \\/  | /\\ |', 'bridge')
    put(0, 14, '============================================================', 'bridge')

    lines = []
    for row in grid:
        line, current = '', None
        for char, color in row:
            if color != current:
                line += COLORS[color]
                current = color
            line += char
        lines.append(line.rstrip() + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write('\x1b[2J\x1b[?25l')
        tick = 0
        while True:
            sys.stdout.write('\x1b[H' + frame(tick))
            sys.stdout.flush()
            tick += 1
            time.sleep(0.16)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
