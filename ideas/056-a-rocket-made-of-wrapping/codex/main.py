"""A little wrapping-paper rocket on its way past the moon."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\x1b[0m"
COLORS = {
    "white": "\x1b[97m", "dim": "\x1b[90m", "gold": "\x1b[93m",
    "pink": "\x1b[95m", "red": "\x1b[91m", "cyan": "\x1b[96m",
    "orange": "\x1b[38;5;208m", "blue": "\x1b[94m",
}


def frame(tick=0):
    """Return a complete, colourised 60 by 18 scene."""
    canvas = [[(' ', 'white') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color='white'):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH and char != ' ':
                    canvas[y][x + i] = (char, color)

    stars = [(2, 2), (11, 5), (19, 1), (28, 4), (35, 2), (57, 2),
             (3, 10), (16, 12), (31, 10), (56, 9), (9, 16), (47, 16), (57, 14)]
    for n, (x, y) in enumerate(stars):
        put(x, y, '✦' if (n + tick) % 4 == 0 else '·', 'gold' if (n + tick) % 4 == 0 else 'dim')
    put(2, 0, 'A LITTLE GIFT FOR THE MOON', 'cyan')
    put(41, 3, " .-''''-.", 'gold')
    put(41, 4, '/  .  .  \\', 'gold')
    put(41, 5, '| .  ◡  . |', 'gold')
    put(41, 6, '\\  .   . /', 'gold')
    put(41, 7, ' `-.__.-\u0027', 'gold')
    put(45, 8, 'MOON', 'dim')

    # A rising rocket, wrapped in striped paper and tied with a bow.
    x = 23 + (tick % 3 - 1)
    top = 4 - (tick % 18)
    for y in range(max(0, top), min(HEIGHT - 1, top + 10)):
        for column in range(x, x + 13):
            canvas[y][column] = (' ', 'white')
    rocket = [
        ('      /\\', 'white'),
        ('     /  \\', 'red'),
        ('    / ★  \\', 'gold'),
        ('   /──────\\', 'white'),
        ('   |╲ ✦ ╱ |', 'pink'),
        ('   | ╲ ╱  |', 'red'),
        ('   |  ◇   |', 'gold'),
        ('   | ╱ ╲  |', 'red'),
        ('  /|╱ ✦ ╲ |\\', 'pink'),
        (' /_|______|_\\', 'white'),
    ]
    for y, (line, color) in enumerate(rocket, top):
        put(x, y, line, color)
    put(x + 5, top + 10, '╲✦╱' if tick % 2 else '╲▲╱', 'orange')
    put(x + 6, top + 11, '▼', 'gold')
    put(x + 6, top + 12, '·', 'red')
    put(2, 17, 'WRAPPED WITH WONDER  ✦  BOUND FOR THE STARS', 'cyan')

    # Switch colour only when needed; each row ends with a reset.
    lines = []
    for row in canvas:
        line, active = [], None
        for char, color in row:
            if color != active:
                line.append(COLORS[color])
                active = color
            line.append(char)
        lines.append(''.join(line).rstrip() + RESET)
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
            time.sleep(0.25)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
