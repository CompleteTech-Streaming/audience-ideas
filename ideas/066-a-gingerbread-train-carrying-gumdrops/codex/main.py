"""A little gingerbread railway, drawn with ANSI terminal colors."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\x1b[0m"
COLORS = {
    "snow": "\x1b[97m", "dim": "\x1b[36m", "cookie": "\x1b[38;5;173m",
    "icing": "\x1b[97m", "red": "\x1b[91m", "green": "\x1b[92m",
    "yellow": "\x1b[93m", "pink": "\x1b[95m", "rail": "\x1b[38;5;180m",
}


def frame(tick=0):
    """Return a complete, bounded picture; tick changes the falling snow."""
    cells = [[(' ', '') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def draw(x, y, text, color):
        for i, char in enumerate(text):
            if 0 <= x + i < WIDTH and 0 <= y < HEIGHT and char != ' ':
                cells[y][x + i] = (char, COLORS[color])

    # A few drifting flakes surround the train without obscuring it.
    for x, y in [(3, 2), (16, 1), (29, 3), (44, 1), (55, 3), (8, 6), (53, 7)]:
        sx, sy = (x + tick // 3) % WIDTH, (y + tick // 5) % 7
        if sy != 1 or not 16 <= sx < 35:
            draw(sx, sy, '*', 'dim')
    draw(16, 1, 'THE GUMDROP EXPRESS', 'yellow')
    draw(45, 3, 'o  .', 'snow')
    draw(44 + tick % 2, 4, '(  )', 'snow')
    draw(46, 5, 'o', 'snow')

    # The candy cargo sits in a frosted gingerbread wagon.
    for x, color in [(8, 'red'), (13, 'green'), (18, 'yellow'), (23, 'pink')]:
        draw(x, 8, r' /\ ', color)
        draw(x, 9, '/__\\', color)
    draw(5, 10, '.~~~~~~~~~~~~~~~~~~~~~.', 'icing')
    draw(5, 11, '|  +   +   +   +   +  |', 'cookie')
    for x in (8, 12, 16, 20, 24):
        draw(x, 11, '+', 'icing')
    draw(5, 12, '|_____________________|', 'cookie')
    draw(8, 13, '(O)             (O)', 'icing')

    # Locomotive faces right; icing outlines its cookie body.
    draw(31, 7, '____________', 'icing')
    draw(31, 8, '|  _  _   |', 'cookie')
    draw(31, 9, '| | || |  |    __', 'cookie')
    draw(31, 10, '| |_||_|  |___|##|_', 'cookie')
    draw(27, 11, '==|  *  *  |~~~~~~~~~\\', 'icing')
    draw(31, 12, '|_________|__________|>', 'cookie')
    draw(33, 13, '(O)     (O)    (o)', 'icing')
    draw(0, 14, '============================================================', 'rail')
    draw(0, 15, '_/___/___/___/___/___/___/___/___/___/___/___/___/___/___/', 'rail')
    draw(17, 17, 'a sweet little holiday journey', 'dim')

    lines = []
    for row in cells:
        line = ''
        active = ''
        for char, color in row:
            if color != active:
                line += color if color else RESET
                active = color
            line += char
        lines.append(line.rstrip() + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one finished picture')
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
            time.sleep(0.2)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
