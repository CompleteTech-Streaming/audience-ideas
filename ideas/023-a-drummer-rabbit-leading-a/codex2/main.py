"""A little toy parade for a 60 by 18 terminal."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\033[0m"
COLORS = {
    "snow": "\033[97m", "dim": "\033[90m", "gold": "\033[93m",
    "pink": "\033[95m", "blue": "\033[96m", "red": "\033[91m",
    "green": "\033[92m",
}


def frame(beat=0):
    """Return a complete frame, including its ANSI colour sequences."""
    canvas = [[(' ', 'snow') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color='snow'):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH:
                    canvas[y][x + i] = (char, color)

    put(3, 1, '✦   THE MOONLIT TOY PARADE   ✦', 'gold')
    put(43, 1, ' *    .  *', 'dim')
    put(6, 3, ' .       *         .          ✧        .', 'dim')
    put(3, 5, '  ★', 'gold')
    put(3, 6, ' /|\\', 'green')
    put(3, 7, '/_|_\\', 'green')
    put(3, 8, '  |', 'gold')
    # A pull-along train and a teddy follow the bandleader.
    put(13, 7, 'o', 'dim')
    put(12, 8, ' o', 'dim')
    put(10, 9, '  ___', 'blue')
    put(10, 10, ' |[] |__', 'blue')
    put(10, 11, '_|___|__|', 'blue')
    put(10, 12, '  o   o', 'gold')
    put(23, 7, 'ʕ •ᴥ• ʔ', 'gold')
    put(23, 8, ' /|♥|\\', 'red')
    put(23, 9, '  | |', 'gold')
    put(23, 10, ' /   \\' if beat % 2 == 0 else '  / \\', 'gold')
    # Long ears, a bright jacket and a side drum identify the leader.
    put(42, 4, '(\\_/) ', 'pink')
    put(42, 5, '( •.•)', 'snow')
    put(42, 6, ' / >', 'snow')
    put(46, 6, '♪' if beat % 2 == 0 else '♫', 'gold')
    put(40, 7, ' /|', 'red')
    put(43, 7, '\\' if beat % 2 == 0 else '/', 'snow')
    put(44, 7, '  /', 'snow')
    put(40, 8, '  |  /', 'red')
    put(40, 9, ' [====]', 'gold')
    put(40, 10, ' | /\\ |', 'red')
    put(40, 11, ' [____]', 'gold')
    put(41, 12, '/   \\' if beat % 2 == 0 else ' \\  /', 'snow')
    put(50, 9, 'TUM' if beat % 2 == 0 else 'PA', 'gold')
    put(2, 14, '❄  ·  ❄  ·  ❄  ·  ❄  ·  ❄  ·  ❄  ·  ❄  ·  ❄  ·  ❄', 'blue')
    put(14, 16, 'A little march through the snow', 'dim')

    lines = []
    for row in canvas:
        parts, current = [], None
        for char, color in row:
            if color != current:
                parts.append(COLORS[color])
                current = color
            parts.append(char)
        lines.append(''.join(parts).rstrip() + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        beat = 0
        while True:
            sys.stdout.write('\033[H' + frame(beat))
            sys.stdout.flush()
            beat += 1
            time.sleep(0.45)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
