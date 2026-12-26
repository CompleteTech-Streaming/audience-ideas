#!/usr/bin/env python3
"""A little toy band, playing for its teddy bear conductor."""
import argparse
import sys
import time

WIDTH, HEIGHT = 59, 18
RESET = "\033[0m"
COLORS = {
    "cream": "\033[38;5;230m", "gold": "\033[38;5;220m",
    "brown": "\033[38;5;180m", "pink": "\033[38;5;211m",
    "blue": "\033[38;5;117m", "red": "\033[38;5;203m",
    "green": "\033[38;5;114m", "dim": "\033[38;5;103m",
}


def picture(frame=0):
    """Return a complete, fixed-size ANSI-colored picture."""
    cells = [[(' ', 'cream') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color='cream'):
        for offset, char in enumerate(text):
            if 0 <= x + offset < WIDTH and 0 <= y < HEIGHT:
                cells[y][x + offset] = (char, color)

    put(2, 0, '✦  THE LITTLE BRASS BAND  ✦', 'gold')
    put(42, 0, '♪  ♫  ♪', 'blue')
    put(0, 1, '────────────────────────────────────────────────────────────', 'dim')
    put(5, 2, '★', 'gold'); put(51, 2, '★', 'gold')
    put(23, 2, 'ʕ•ᴥ•ʔ', 'brown')
    put(18, 3, '───╭─(   )─╮', 'brown')
    put(19, 4, '♪', 'pink'); put(24, 4, '│ ♡ │', 'pink')
    put(22, 5, '╰─┬─╯', 'brown')
    put(24, 6, '╱ ╲', 'brown')
    put(17, 4 if frame % 2 else 2, '╱', 'cream')
    put(12, 3 if frame % 2 else 2, '♪', 'blue')
    put(38, 3 if frame % 2 else 4, '♫', 'pink')
    put(3, 8, 'TOOT!', 'gold'); put(23, 8, 'POM!', 'red'); put(45, 8, 'PARP!', 'gold')
    put(3, 9, '┌─┐', 'blue'); put(23, 9, 'ʕ•ᴥ•ʔ', 'pink'); put(45, 9, '╭──╮', 'green')
    put(3, 10, '│•│', 'blue'); put(22, 10, '╭─┴─╮', 'pink'); put(45, 10, '│••│', 'green')
    put(2, 11, '╭┴─┴╮', 'blue'); put(21, 11, '│ ║ │', 'pink'); put(44, 11, '╭┴──┴╮', 'green')
    put(7, 11, '──<', 'gold'); put(28, 11, '╭───╮', 'red'); put(50, 11, '╭───◖', 'gold')
    put(2, 12, '│   │', 'blue'); put(21, 12, '╰─┬─╯', 'pink'); put(28, 12, '│ ✦ │', 'red'); put(44, 12, '│    │', 'green'); put(50, 12, '╰─┬─╯', 'gold')
    put(3, 13, '┴ ┴', 'blue'); put(23, 13, '┴ ┴', 'pink'); put(28, 13, '╰───╯', 'red'); put(45, 13, '┴  ┴', 'green')
    put(0, 14, '━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'gold')
    put(3, 15, 'TIN TRUMPET', 'blue'); put(22, 15, 'TEDDY DRUM', 'pink'); put(44, 15, 'TOY TUBA', 'green')
    put(15, 17, 'A LITTLE MUSIC, A LOT OF JOY', 'cream')

    lines = []
    for row in cells:
        current = None
        line = ''
        for char, color in row:
            if color != current:
                line += COLORS[color]
                current = color
            line += char
        lines.append(line.rstrip() + RESET)
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one picture and exit')
    args = parser.parse_args(argv)
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        frame = 0
        while True:
            sys.stdout.write('\033[H' + picture(frame) + '\n')
            sys.stdout.flush()
            frame += 1
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
