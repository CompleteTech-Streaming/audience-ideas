"""A tiny, terminal-sized Christmas flight."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\033[0m"
COLORS = {"snow": "\033[97m", "gold": "\033[93m", "red": "\033[91m",
          "blue": "\033[94m", "dim": "\033[90m", "cyan": "\033[96m"}


def frame(tick=0):
    """Return one complete picture, including ANSI color escapes."""
    cells = [[(' ', None) for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH and char != ' ':
                    cells[y][x + i] = (char, color)

    put(2, 0, '✦  THE GREAT GOOSE EXPRESS  ✦', 'gold')
    put(39, 1, '✧       *      ✦', 'dim')
    for x, y in [(4, 3), (22, 2), (34, 4), (54, 5), (8, 11),
                 (28, 12), (48, 11), (17, 15), (56, 14)]:
        put(x, y, '✧' if (x + tick) % 2 else '·', 'cyan')

    def goose(x, y, up):
        # The leading neck points left, while the wing changes with each beat.
        put(x + 5, y, ' /\\' if up else ' __', 'snow')
        put(x, y + 1, '>(o)___', 'snow')
        put(x + 5, y + 2, '\\___>~', 'snow')
        put(x, y + 1, '>', 'gold')

    # Fine traces sit behind the flock.
    put(13, 7, '······························', 'dim')
    put(26, 10, '·················', 'dim')
    goose(3, 5, tick % 2 == 0)
    goose(15, 8, tick % 2 != 0)
    goose(25, 5, tick % 2 == 0)
    put(42, 7, '  *', 'gold')
    put(40, 8, ' [☆]', 'red')
    put(39, 9, ' /___\\', 'red')
    put(38, 10, "'\\____/", 'red')
    put(38, 11, '  \\____\\__', 'gold')
    put(39, 12, '~~~~~~~~~~~', 'gold')
    put(0, 14, r'  /\     /\       /\        /\     /\       /\ ', 'blue')
    put(0, 15, r'_/  \___/  \_____/  \______/  \___/  \_____/  \_', 'blue')
    put(2, 16, '❄  delivering a little holiday cheer', 'cyan')
    put(2, 17, '   Ctrl+C to land', 'dim')

    lines = []
    for row in cells:
        parts, current = [], None
        # Trim empty columns while retaining the fixed vertical composition.
        for char, color in row[:next((i + 1 for i in range(WIDTH - 1, -1, -1)
                                      if row[i][0] != ' '), 0)]:
            if color != current:
                parts.append(COLORS[color] if color else RESET)
                current = color
            parts.append(char)
        lines.append(''.join(parts) + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description='Watch a flock pull a tiny sleigh.')
    parser.add_argument('--once', action='store_true', help='print one picture and exit')
    args = parser.parse_args()
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        tick = 0
        while True:
            sys.stdout.write('\033[H' + frame(tick) + '\n')
            sys.stdout.flush()
            time.sleep(0.45)
            tick += 1
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
