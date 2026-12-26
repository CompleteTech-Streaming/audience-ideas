"""A tiny, festive tower that is just a little too tall."""

import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\033[0m"
COLORS = {
    "snow": "\033[97m", "gold": "\033[93m", "red": "\033[91m",
    "green": "\033[92m", "blue": "\033[94m", "pink": "\033[95m",
    "dim": "\033[90m", "cyan": "\033[96m",
}


class Canvas:
    def __init__(self):
        self.cells = [[(' ', 'snow') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def text(self, x, y, text, color='snow'):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH:
                    self.cells[y][x + i] = (char, color)

    def render(self):
        lines = []
        for row in self.cells:
            line, previous = '', None
            for char, color in row:
                if color != previous:
                    line += COLORS[color]
                    previous = color
                line += char
            lines.append(line.rstrip() + RESET)
        return '\n'.join(lines)


def present(c, x, y, width, color):
    """Draw a ribbon-wrapped box with its bow one row above."""
    middle = width // 2
    c.text(x + middle - 1, y - 1, '><', 'gold')
    c.text(x, y, '┌' + '─' * (width - 2) + '┐', color)
    c.text(x, y + 1, '│' + ' ' * (middle - 1) + '│' + ' ' * (width - middle - 2) + '│', color)
    c.text(x + middle, y + 1, '│', 'gold')
    c.text(x, y + 2, '└' + '─' * (width - 2) + '┘', color)
    c.text(x + middle, y, '┬', 'gold')
    c.text(x + middle, y + 2, '┴', 'gold')


def picture(frame=0):
    c = Canvas()
    c.text(2, 0, '✦  THE WOBBLY PRESENT WORKSHOP  ✦', 'gold')
    c.text(3, 2, 'Let me just add one more...', 'cyan')
    for x, y in [(4, 5), (27, 4), (53, 3), (56, 10), (23, 10)]:
        c.text(x, y, '✧', 'dim')
    # A little elf, reaching toward the tower.
    c.text(9, 6, '   /\\', 'green')
    c.text(9, 7, '  /  \\_', 'green')
    c.text(9, 8, ' (•  •)', 'gold')
    c.text(9, 9, '  \\ᴗ /', 'gold')
    c.text(9, 10, '  /|\\___', 'green')
    c.text(9, 11, ' / |      *', 'green')
    c.text(9, 12, '   |', 'red')
    c.text(9, 13, '  / \\', 'red')
    c.text(9, 14, ' _/ \\_', 'green')
    # The top two gifts sway together while the base stays planted.
    sway = (0, 1, 2, 1, 0, -1, -2, -1)[frame % 8]
    present(c, 34, 12, 17, 'red')
    present(c, 36 + sway // 2, 9, 13, 'blue')
    present(c, 38 + sway, 6, 9, 'pink')
    c.text(48 + sway, 6, '~', 'gold')
    c.text(50 + sway, 5, '~', 'gold')
    c.text(2, 15, '❄' + '─' * 54 + '❄', 'snow')
    c.text(4, 16, 'One more gift...  wobble, wobble!', 'gold')
    c.text(4, 17, 'Ctrl+C to leave the workshop', 'dim')
    return c.render()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one finished picture')
    args = parser.parse_args(argv)
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        frame = 0
        while True:
            sys.stdout.write('\033[H' + picture(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(0.3)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
