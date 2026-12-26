"""A little carol in the snow, drawn with ANSI terminal colours."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\x1b[0m"
COLORS = {
    "sky": "\x1b[38;5;110m", "snow": "\x1b[38;5;255m",
    "gold": "\x1b[38;5;221m", "lamp": "\x1b[38;5;180m",
    "red": "\x1b[38;5;203m", "blue": "\x1b[38;5;117m",
    "green": "\x1b[38;5;150m", "dim": "\x1b[38;5;67m",
}


def frame(tick=0):
    """Return one complete frame, with colour but no cursor controls."""
    canvas = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color='snow'):
        for dx, char in enumerate(text):
            if 0 <= x + dx < WIDTH and 0 <= y < HEIGHT and char != ' ':
                canvas[y][x + dx] = (char, color)

    # Falling flakes move in small loops, away from the characters' faces.
    for i, (x, y) in enumerate([(2, 1), (10, 3), (19, 1), (33, 2),
                                 (44, 1), (55, 3), (5, 7), (52, 7),
                                 (36, 5), (16, 6), (57, 10)]):
        put(x, (y + tick + i % 2) % 11, '·' if i % 2 else '*', 'dim')
    put(3, 0, 'THE LITTLE SNOW CHOIR', 'blue')
    put(24, 2, '♪', 'gold')
    put(35, 3, '♫' if tick % 2 == 0 else '♪', 'gold')
    put(48, 5, '♪', 'gold')

    # A warm old-fashioned streetlamp.
    put(7, 3, '  __', 'lamp')
    put(7, 4, ' /__\\', 'lamp')
    put(7, 5, ' |', 'lamp'); put(10, 5, '*', 'gold'); put(11, 5, '|', 'lamp')
    put(7, 6, ' |', 'lamp'); put(10, 6, '✦', 'gold'); put(11, 6, '|', 'lamp')
    put(7, 7, ' \\__/', 'lamp')
    for y in range(8, 15):
        put(9, y, '||', 'lamp')
    put(7, 15, '_/  \\_', 'lamp')
    put(3, 5, '·', 'gold'); put(15, 5, '·', 'gold')

    # Three singers with hats, scarves, songbooks and changing mouths.
    mouths = ('o', 'O') if tick % 2 == 0 else ('O', 'o')
    for n, (x, scarf) in enumerate([(19, 'red'), (31, 'blue'), (43, 'green')]):
        put(x + 2, 6, '___', scarf)
        put(x + 1, 7, '_|___|_', scarf)
        put(x + 1, 8, '(• •)', 'snow')
        put(x + 2, 9, '( ' + mouths[n % 2] + ' )', 'snow')
        put(x, 10, '==|===', scarf)
        put(x + 2, 11, '/ : \\', 'snow')
        put(x - 1, 12, '\\', 'lamp'); put(x + 1, 12, '/\\_/\\', 'gold'); put(x + 7, 12, '/', 'lamp')
        put(x + 1, 13, '| ♪ |', 'gold')
        put(x + 1, 14, '\\___/', 'snow')
        put(x, 15, '(___ ___)', 'snow')
    put(0, 16, '___/~~~~\\____/~~~~~\\____/~~~~\\____/~~~~~\\____/~~~~\\____', 'blue')
    put(16, 17, 'a carol in the snow  ♪', 'sky')

    lines = []
    for row in canvas:
        # Trim spaces so no line wraps at the right edge of a 60-column terminal.
        while row and row[-1][0] == ' ':
            row.pop()
        line, active = '', None
        for char, color in row:
            if color != active:
                line += COLORS[color]
                active = color
            line += char
        lines.append(line + RESET)
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description='A choir of snowmen under a streetlamp')
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args(argv)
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
            time.sleep(0.45)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
