"""A little winter street, lit one lantern at a time."""
import argparse
import itertools
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\033[0m"
COLORS = {
    "sky": "\033[38;5;110m", "snow": "\033[38;5;255m",
    "house": "\033[38;5;109m", "window": "\033[38;5;222m",
    "lamp": "\033[38;5;247m", "light": "\033[38;5;220m",
    "dim": "\033[38;5;240m", "road": "\033[38;5;110m",
}
LAMP_X = (15, 35, 55)


def picture(lit=3, tick=0):
    """Return a complete, ANSI-coloured 60 by 18 picture."""
    canvas = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for offset, char in enumerate(text):
                if 0 <= x + offset < WIDTH:
                    canvas[y][x + offset] = (char, color)

    # The quiet sky and a crescent moon.
    for x, y in ((3, 1), (14, 2), (22, 0), (34, 2), (43, 1), (56, 2), (19, 4), (53, 4)):
        put(x, y, '·' if (x + tick) % 3 else '*', 'snow')
    put(51, 0, '☾', 'window')
    put(22, 1, ' W I N T E R  E V E N I N G ', 'snow')

    # Distant roofs and warm windows sit behind the street lamps.
    for x in (1, 21, 41):
        put(x, 5, r'    /\    ', 'snow')
        put(x, 6, r'   /  \   ', 'snow')
        put(x, 7, r'  /____\  ', 'snow')
        put(x, 8, '  | [] |  ', 'house')
        put(x, 9, '  |    |  ', 'house')
        put(x, 10, '  | [] |  ', 'house')
        put(x, 11, '__|____|__', 'snow')
        put(x + 4, 8, '[]', 'window')
        put(x + 4, 10, '[]', 'window')
    put(0, 12, '❄' + '─' * 58 + '❄', 'snow')
    put(0, 15, '  ·       ·         ·       ·         ·       ·        ·', 'road')
    put(0, 17, '  ~  ~     ~   ~      ~  ~     ~   ~      ~  ~     ~', 'snow')

    for i, x in enumerate(LAMP_X):
        on = i < max(0, min(lit, len(LAMP_X)))
        color = 'light' if on else 'dim'
        if on:
            put(x - 3, 5, '·', color)
            put(x + 3, 5, '·', color)
            put(x - 3, 7, '╲', color)
            put(x + 3, 7, '╱', color)
        put(x - 1, 5, '┌─┐', 'lamp')
        put(x - 1, 6, '│●│' if on else '│·│', color)
        put(x - 1, 7, '└┬┘', 'lamp')
        for y in range(8, 14):
            put(x, y, '│', 'lamp')
        put(x - 1, 14, '─┴─', 'lamp')
    lines = []
    for row in canvas:
        line, current = '', None
        for char, color in row:
            if color != current:
                line += COLORS[color]
                current = color
            line += char
        lines.append(line.rstrip() + RESET)
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print the fully lit street')
    args = parser.parse_args(argv)
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        for tick in itertools.count():
            # Pause on the fully lit street before beginning again.
            lit = min((tick % 21) // 3, len(LAMP_X))
            sys.stdout.write('\033[H' + picture(lit, tick) + RESET)
            sys.stdout.flush()
            time.sleep(0.35)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
