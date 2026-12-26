"""A little train braves a winter night. Run with --once for a still."""
import argparse
import math
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\033[0m"
COLORS = {
    "sky": "\033[38;5;67m", "snow": "\033[38;5;195m",
    "mountain": "\033[38;5;110m", "bridge": "\033[38;5;103m",
    "train": "\033[38;5;160m", "metal": "\033[38;5;250m",
    "light": "\033[38;5;229m", "steam": "\033[38;5;255m",
    "water": "\033[38;5;74m",
}


class Canvas:
    def __init__(self):
        self.cells = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(self, x, y, text, color, opaque=False):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH and (char != ' ' or opaque):
                    self.cells[y][x + i] = (char, color)

    def render(self):
        lines = []
        for row in self.cells:
            current = None
            pieces = []
            for char, color in row:
                if color != current:
                    pieces.append(COLORS[color])
                    current = color
                pieces.append(char)
            lines.append(''.join(pieces).rstrip() + RESET)
        return '\n'.join(lines)


def frame(tick=0):
    c = Canvas()
    # Distant ridges sit behind the train, bridge and snow.
    c.put(0, 7, '   /\\       /\\          /\\       /\\         /\\', 'mountain')
    c.put(0, 8, ' _/  \\_/\\_/  \\___/\\__/  \\_/\\_/  \\__/\\_/  \\_', 'mountain')
    c.put(0, 9, '/  /\\    /\\       /  \\       /\\       /  \\      \\', 'mountain')
    # A masonry viaduct across the frozen valley.
    c.put(0, 12, '============================================================', 'snow')
    c.put(0, 13, r'##/¯¯¯¯¯¯\####/¯¯¯¯¯¯\####/¯¯¯¯¯¯\####/¯¯¯¯¯¯\####/¯¯¯¯¯¯\##', 'bridge')
    c.put(0, 14, '##|      |####|      |####|      |####|      |####|      |##', 'bridge')
    c.put(0, 15, '##|      |####|      |####|      |####|      |####|      |##', 'bridge')
    c.put(0, 16, '~~  ~~~  ~~~~  ~~  ~~~~  ~~~  ~~~~  ~~  ~~~~  ~~~  ~~~~  ~', 'water')
    c.put(0, 17, '   ~~~       ~~~~       ~~~       ~~~~       ~~~       ~~~', 'water')
    # The locomotive and its carriage slide together across the bridge.
    x = 10 + int(7 * math.sin(tick / 18))
    c.put(x + 31, 4, 'o  (  .', 'steam')
    c.put(x + 28, 5, '(  )  o', 'steam')
    c.put(x + 30, 6, 'o  )', 'steam')
    c.put(x, 8, '  __________________    ____', 'metal', opaque=True)
    c.put(x, 9, ' | []  []  []  []  |  | [] |____', 'train', opaque=True)
    c.put(x, 10, '|__________________|__|____|____) >', 'train', opaque=True)
    c.put(x, 11, '  o--o        o--o      O--O--O', 'metal')
    c.put(x + 34, 10, '*', 'light')
    # Snow drifts diagonally; it never obscures the locomotive or bridge.
    for n in range(55):
        sx = (n * 19 + (n * n * 7) + tick * (1 + n % 2)) % WIDTH
        sy = (n * 7 + n // 4 + tick // 2) % 12
        if c.cells[sy][sx][0] == ' ' and not (8 <= sy <= 11 and x <= sx < x + 35):
            c.put(sx, sy, '*' if n % 5 == 0 else ('.' if n % 2 else '·'), 'snow')
    return c.render()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        tick = 0
        while True:
            sys.stdout.write('\033[H' + frame(tick))
            sys.stdout.flush()
            tick += 1
            time.sleep(0.12)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
