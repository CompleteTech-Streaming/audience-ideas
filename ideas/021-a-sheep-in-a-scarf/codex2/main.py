"""A little sheep watches the snow. Run with --once for a still picture."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\x1b[0m"
COLORS = {"sky": "\x1b[38;5;153m", "snow": "\x1b[38;5;231m",
          "wool": "\x1b[38;5;230m", "face": "\x1b[38;5;252m",
          "scarf": "\x1b[38;5;203m", "gold": "\x1b[38;5;222m"}
FLAKES = [(4, 2), (14, 4), (25, 1), (38, 3), (51, 1), (56, 5),
          (7, 8), (19, 6), (43, 7), (53, 10), (3, 12), (31, 4)]


def frame(tick=0):
    """Return a complete, coloured 60 by 18 frame for a given moment."""
    canvas = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH:
                    canvas[y][x + i] = (char, color)

    put(3, 0, 'A LITTLE SNOWFALL', 'gold')
    put(37, 0, '*  winter wishes  *', 'gold')
    for i, (x, y) in enumerate(FLAKES):
        yy = 1 + (y - 1 + tick // (2 + i % 3)) % 12
        put((x + (tick // 5 if i % 2 else 0)) % WIDTH, yy,
            '*' if i % 3 else '+', 'snow')
    put(34, 4, '.--- counting snow ----.', 'sky')
    put(34, 5, '|  one... two...       |', 'sky')
    put(34, 6, '|  snowflakes: {:>3}     |'.format((tick + 3) % 1000), 'gold')
    put(34, 7, "'----------------------'", 'sky')
    # Wool, face, and scarf are separate layers so their colours stay distinct.
    put(9, 8, '    .-~~~-._     ', 'wool')
    put(9, 9, ' .-(  fluffy  )-.     /\\_/\\', 'wool')
    put(9, 10, '(  sheepy wool  )---( o o )', 'wool')
    put(29, 10, '( o o )', 'face')
    put(9, 11, r' `-(_________)-\     \_v_/', 'wool')
    put(30, 11, r'\_v_/', 'face')
    put(18, 12, ' / /  / /    ==##==', 'scarf')
    put(18, 13, '/_/  /_/       ##', 'face')
    put(33, 13, '##', 'scarf')
    put(33, 14, '##~', 'scarf')
    put(0, 15, '  .    .     .    .      .    .     .       .    .     .', 'snow')
    put(0, 16, '~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~', 'sky')
    put(2, 17, 'Let it snow!                      Ctrl+C to say goodnight', 'gold')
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write('\x1b[?25l')
        tick = 0
        while True:
            sys.stdout.write('\x1b[H' + frame(tick))
            sys.stdout.flush()
            tick += 1
            time.sleep(0.3)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
