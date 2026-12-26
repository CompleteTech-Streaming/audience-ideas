"""A little animated toy shop window, drawn with ANSI terminal colours."""
import argparse
import sys
import time

WIDTH, HEIGHT = 58, 18
RESET = "\033[0m"
COLORS = {
    "frame": "\033[38;5;180m", "glass": "\033[38;5;153m",
    "snow": "\033[38;5;255m", "gold": "\033[38;5;221m",
    "red": "\033[38;5;203m", "green": "\033[38;5;114m",
    "blue": "\033[38;5;117m", "purple": "\033[38;5;183m",
    "dim": "\033[38;5;109m",
}


def picture(frame=0):
    """Return a complete coloured frame, including a reset on each line."""
    cells = [[(' ', 'glass') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH:
                    cells[y][x + i] = (char, color)

    put(0, 0, '╔' + '═' * 56 + '╗', 'frame')
    put(0, 1, '║' + ' ' * 15 + '✦  THE TOY WINDOW  ✦' + ' ' * 21 + '║', 'gold')
    put(0, 2, '╠' + '═' * 56 + '╣', 'frame')
    for y in range(3, 16):
        put(0, y, '║', 'frame')
        put(57, y, '║', 'frame')
    put(0, 16, '╠' + '═' * 56 + '╣', 'frame')
    put(0, 17, '╚' + '═' * 56 + '╝', 'frame')

    for x, y in [(5, 4), (16, 6), (27, 4), (39, 6), (51, 4)]:
        put(x, y, '✦' if (frame + x) % 4 else '·', 'gold')
    put(4, 5, '  /\\', 'green')
    put(4, 6, ' /  \\', 'green')
    put(4, 7, '/_★__\\', 'green')
    put(4, 8, '  ||', 'frame')
    put(43, 5, '┌──────┐', 'red')
    put(43, 6, '│  ✳   │', 'red')
    put(43, 7, '└──────┘', 'red')

    # The tops wobble through four silhouettes while remaining on their shelf.
    tops = [('  |  ', ' /◆\\ ', '  V  '),
            ('  /  ', ' /◆> ', '  v  '),
            ('  |  ', ' <◆> ', '  V  '),
            ('  \\  ', ' <◆\\ ', '  v  ')]
    for x, phase, color in [(18, 0, 'red'), (29, 1, 'blue'), (39, 2, 'purple')]:
        for dy, line in enumerate(tops[(frame + phase) % len(tops)]):
            put(x, 8 + dy, line, color)
    put(14, 11, '━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━', 'frame')

    # Wrap the entire train through the window, clipping it at either edge.
    train = [('      ┌─┐', 'blue'), ('  ┌───┤●│', 'blue'),
             ('  └─O─┴O┘', 'gold')]
    x = 1 + (frame % 65) - 9
    for dy, (line, color) in enumerate(train):
        for i, char in enumerate(line):
            px = x + i
            if 1 <= px <= 56 and char != ' ':
                put(px, 12 + dy, char, color)
    put(1, 15, '═' * 56, 'dim')

    lines = []
    for row in cells:
        line, current = '', None
        for char, color in row:
            if color != current:
                line += COLORS[color]
                current = color
            line += char
        lines.append(line + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(picture(24))
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        frame = 0
        while True:
            sys.stdout.write('\033[H' + picture(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(0.12)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
