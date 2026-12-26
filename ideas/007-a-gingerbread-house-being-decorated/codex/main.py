"""A tiny gingerbread house, decorated one layer at a time."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\033[0m"
COLORS = {
    "snow": "\033[38;5;255m", "dim": "\033[38;5;110m",
    "cookie": "\033[38;5;173m", "icing": "\033[38;5;231m",
    "red": "\033[38;5;203m", "green": "\033[38;5;120m",
    "gold": "\033[38;5;221m", "pink": "\033[38;5;218m",
}


def picture(stage=5):
    """Compose a frame, clipping writes to the terminal-sized canvas."""
    canvas = [[(' ', None) for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH:
                    canvas[y][x + i] = (char, color)

    put(18, 0, 'THE GINGERBREAD HOUSE', 'gold')
    for x, y in [(5, 2), (51, 2), (10, 6), (54, 8), (4, 11), (49, 12)]:
        put(x, y, '*', 'dim')
    put(23, 3, ' /\\ ', 'cookie')
    put(22, 4, ' /  \\ ', 'cookie')
    put(21, 5, ' /    \\ ', 'cookie')
    put(20, 6, ' /      \\ ', 'cookie')
    put(19, 7, ' /________\\ ', 'cookie')
    for y in range(8, 14):
        put(20, y, '|          |', 'cookie')
    put(18, 14, '==============', 'cookie')
    put(2, 15, '~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~', 'snow')
    if stage >= 1:
        for x, y, text in [(23, 3, ' /\\ '), (22, 4, ' /  \\ '),
                           (21, 5, ' /    \\ '), (20, 6, ' /      \\ ')]:
            put(x, y, text, 'icing')
        put(19, 7, ' /~~~~~~~~\\ ', 'icing')
        put(20, 14, '~~~~~~~~~~', 'icing')
    if stage >= 2:
        put(21, 9, '[+]', 'gold')
        put(28, 9, '[+]', 'gold')
        put(24, 10, ' ____ ', 'icing')
        put(24, 11, '|    |', 'icing')
        put(24, 12, '|  o |', 'icing')
        put(24, 13, '|____|', 'icing')
    if stage >= 3:
        for x, y, color in [(24, 5, 'red'), (26, 5, 'green'),
                            (22, 6, 'pink'), (25, 6, 'gold'), (27, 6, 'red'),
                            (21, 8, 'red'), (23, 8, 'green'), (25, 8, 'pink'),
                            (27, 8, 'gold'), (29, 8, 'red')]:
            put(x, y, 'o', color)
    if stage >= 4:
        put(13, 12, ' _', 'red')
        put(13, 13, '| |', 'icing')
        put(13, 14, '| |', 'red')
        put(36, 12, ' _', 'red')
        put(36, 13, '| |', 'icing')
        put(36, 14, '| |', 'red')
        put(7, 14, '  *', 'green')
        put(7, 15, ' /\\', 'green')
        put(44, 14, ' *', 'green')
        put(44, 15, '/\\', 'green')
    if stage >= 5:
        put(25, 2, '*', 'gold')
        put(17, 17, 'Made with holiday cheer!', 'pink')
    else:
        put(20, 17, 'Decorating' + '.' * (stage % 4), 'pink')

    lines = []
    for row in canvas:
        line, current = '', None
        for char, color in row:
            if color != current:
                line += COLORS[color] if color else RESET
                current = color
            line += char
        lines.append(line.rstrip() + RESET)
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print the finished house')
    args = parser.parse_args(argv)
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        while True:
            for stage in range(6):
                sys.stdout.write('\033[H' + picture(stage))
                sys.stdout.flush()
                time.sleep(2 if stage == 5 else 0.8)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
