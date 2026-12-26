"""A little robin arrives on a winter branch."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = '\x1b[0m'
COLORS = {
    'sky': '\x1b[38;5;110m', 'snow': '\x1b[38;5;255m',
    'dim': '\x1b[38;5;67m', 'wood': '\x1b[38;5;137m',
    'bird': '\x1b[38;5;180m', 'red': '\x1b[38;5;167m',
    'dark': '\x1b[38;5;235m', 'gold': '\x1b[38;5;221m',
}


def picture(frame=0, landed=True):
    """Return a complete, bounded, coloured frame."""
    cells = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH and char != ' ':
                    cells[y][x + i] = (char, color)

    # The flakes drift gently, while the distant stars stay still.
    for x, y in [(3, 2), (14, 5), (23, 1), (37, 4), (51, 2),
                 (6, 10), (18, 8), (47, 9), (56, 6), (38, 1)]:
        put((x + frame // 3) % WIDTH, y, '·', 'snow')
    for x, y in [(8, 1), (29, 3), (45, 6), (55, 11)]:
        put(x, y, '✧', 'dim')

    put(3, 0, '✦  A LITTLE WINTER VISITOR', 'snow')
    put(12, 13, '___      ____       _________', 'snow')
    put(7, 14, '___/   \\____/    \\_____/         \\____', 'snow')
    put(5, 15, '  \\________________________________________', 'wood')
    put(13, 16, '\\___/      \\___       \\___/      \\___/', 'wood')
    put(33, 17, 'a quiet place to rest  ✦', 'dim')

    # Approach from the left and above, then settle with feet on the snow.
    if landed:
        x, y = 29, 8
    else:
        x = -8 + frame * 3
        y = max(2, 8 - (31 - x) // 7)
    put(x + 4, y, ' ,_ ', 'bird')
    put(x + 3, y + 1, "(• )>", 'bird')
    put(x + 4, y + 1, '•', 'dark')
    put(x + 7, y + 1, '>', 'gold')
    put(x, y + 2, "\\(   )", 'bird')
    put(x + 2, y + 2, '♥♥', 'red')
    put(x + 1, y + 3, " '---'", 'bird')
    put(x + 3, y + 4, '/\\', 'gold')
    if not landed and frame % 2 == 0:
        put(x - 1, y + 1, '〃', 'bird')

    lines = []
    for row in cells:
        line = ''
        current = None
        for char, color in row:
            if color != current:
                line += COLORS[color]
                current = color
            line += char
        lines.append(line.rstrip() + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='show the finished picture')
    args = parser.parse_args()
    if args.once:
        print(picture())
        return
    try:
        print('\x1b[?25l\x1b[2J', end='', flush=True)
        frame = 0
        while True:
            landed = frame >= 13
            print('\x1b[H' + picture(frame, landed), end='', flush=True)
            time.sleep(0.14 if not landed else 0.35)
            frame += 1
    except KeyboardInterrupt:
        pass
    finally:
        print(RESET + '\x1b[?25h', flush=True)


if __name__ == '__main__':
    main()
