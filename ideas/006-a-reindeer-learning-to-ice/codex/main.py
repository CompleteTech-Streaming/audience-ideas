"""A tiny reindeer learns to skate, one wobbly lap at a time."""
import argparse
import sys
import time

WIDTH, HEIGHT = 59, 18
RESET = "\x1b[0m"
COLORS = {"sky": "\x1b[38;5;153m", "snow": "\x1b[38;5;255m",
          "tree": "\x1b[38;5;78m", "ice": "\x1b[38;5;117m",
          "deer": "\x1b[38;5;180m", "red": "\x1b[38;5;203m",
          "gold": "\x1b[38;5;221m"}


def frame(tick=0):
    """Return a bounded, coloured frame; tick selects a skating pose."""
    cells = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for i, char in enumerate(text):
                if 0 <= x + i < WIDTH:
                    cells[y][x + i] = (char, color)

    put(2, 0, ' *       .       *       .         *       .       *', 'gold')
    put(3, 1, 'A LITTLE WOBBLE ON THE POND', 'snow')
    put(44, 2, '  .  *  .', 'gold')
    put(1, 3, '    *        .                         .', 'sky')
    for x, y in [(2, 5), (48, 5), (54, 6)]:
        for dy, line in enumerate(['  /\\  ', ' /  \\ ', '/_**_\\', '  ||  ']):
            put(x, y + dy, line, 'tree')
    put(0, 9, '___________                                    _____________', 'snow')
    put(0, 10, '           \\__________________________________/             ', 'snow')
    put(1, 12, '    .      ~      .       ~       .       ~       .', 'ice')
    put(2, 14, '       ~        .       ~       .        ~', 'ice')
    put(35, 13, '  .-~~~~-.', 'ice')
    put(35, 14, "  `-.__.-'", 'ice')
    put(0, 16, '____________________________________________________________', 'snow')
    put(2, 17, 'Little steps, big dreams!   *   Ctrl+C to leave', 'snow')

    # The body sways and the skates alternate as the learner glides.
    x = 23 + (tick % 12 if tick % 24 < 12 else 23 - tick % 24) - 6
    poses = [
        ['  \\  /', ' \\ \\//', '  \\//   .--.', '  (o o) /    \\', '  / V \\/  /  |', ' /  ^  \\_/ / /', '     |  |  |', '    _/  /_/'],
        ['  \\  /', ' \\ \\//', '  \\//   .--.', '  (o o) /    \\', '  / V \\/  /  |', ' /  ^  \\_/ / /', '      | /  |', '     _/   _/']
    ]
    for dy, line in enumerate(poses[(tick // 2) % 2]):
        put(x, 3 + dy, line, 'deer')
    put(x + 4, 7, 'o', 'red')
    put(x + 1, 11, '  __/    __/', 'ice')
    put(x + 14, 8, ' .', 'snow')
    put(x + 15, 9, "'", 'snow')

    lines = []
    for row in cells:
        parts, previous = [], None
        for char, color in row:
            if color != previous:
                parts.append(COLORS[color])
                previous = color
            parts.append(char)
        lines.append(''.join(parts).rstrip() + RESET)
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
            time.sleep(0.18)
            tick += 1
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
