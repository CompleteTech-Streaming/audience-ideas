"""A small winter street, drawn with ANSI colours."""
import argparse
import sys
import time

WIDTH, HEIGHT = 58, 17
RESET = '\x1b[0m'
COLOURS = {'sky': '\x1b[38;5;110m', 'snow': '\x1b[38;5;255m',
           'house': '\x1b[38;5;67m', 'lamp': '\x1b[38;5;180m',
           'glow': '\x1b[38;5;220m', 'fox': '\x1b[38;5;173m',
           'white': '\x1b[38;5;230m', 'dark': '\x1b[38;5;240m'}


def frame(tick=0):
    """Return a complete, bounded picture; tick moves snow and lamp light."""
    chars = [[' ' for _ in range(WIDTH)] for _ in range(HEIGHT)]
    colours = [['sky' for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, colour):
        if 0 <= y < HEIGHT:
            for offset, char in enumerate(text):
                px = x + offset
                if 0 <= px < WIDTH and char != ' ':
                    chars[y][px] = char
                    colours[y][px] = colour

    # Distant roofs and warm windows frame the little street.
    for y, text in enumerate([
        '       .       *                 .             .',
        '   .                         .             *',
        '          .        .                    .',
        '      /\\                 .                    /\\',
        '  ___/  \\___                               __/  \\___',
        ' /__________\\        .                    /_________\\',
        ' |  _    _  |                             |  _   _  |',
        ' | | |  | | |                             | | | | | |',
        ' | |_|  |_| |                             | |_| |_| |',
        ' |    __    |                             |   __    |',
        ' |   |  |   |                             |  |  |   |',
        '_|___|__|___|_____________________________|__|__|___|_',
    ]):
        put(2, y, text, 'house' if y >= 3 else 'sky')
    for x, y in [(6, 7), (11, 7), (47, 7), (51, 7)]:
        put(x, y, 'o', 'glow')

    # The lamp, its pool of light, and the fox's long lighting taper.
    put(27, 2, '  .', 'glow')
    put(27, 3, ' /_\\', 'lamp')
    put(27, 4, ' |*|', 'glow' if tick % 4 != 3 else 'white')
    put(27, 5, ' |*|', 'glow')
    put(27, 6, ' \\_/', 'lamp')
    for y in range(7, 14):
        put(29, y, '|', 'lamp')
    put(27, 14, '__|__', 'lamp')
    put(30, 5, '  .', 'glow')
    put(32, 6, '/', 'lamp')
    put(31, 7, '/', 'lamp')
    put(30, 8, '/', 'lamp')

    # A pointy-eared fox, scarf, paws and a sweeping white-tipped tail.
    put(34, 8, '/\\  /\\', 'fox')
    put(33, 9, '(  o.o )', 'fox')
    put(34, 10, '>  ^  <', 'white')
    put(32, 11, '/==\\_/==\\', 'fox')
    put(31, 12, '/  /|   |  \\__', 'fox')
    put(30, 13, '   / |   |     \\', 'fox')
    put(31, 14, '  /__|___|  /\\_/', 'fox')
    put(43, 14, '\\_/', 'white')
    put(2, 15, '~~~  ~~~~~       ~~~  ~~~~~~~       ~~~~  ~~~~~  ~~~', 'snow')
    put(5, 16, 'A little light on a winter night', 'white')

    # Snow drifts only through the open sky, never over the illustration.
    for x, y in [(2, 0), (14, 1), (21, 0), (38, 1), (52, 0), (18, 2), (44, 2)]:
        yy = (y + tick // 2) % 3
        xx = (x + tick // 5) % WIDTH
        if chars[yy][xx] == ' ':
            put(xx, yy, '·', 'snow')

    lines = []
    for row, palette in zip(chars, colours):
        line, current = '', None
        for char, colour in zip(row, palette):
            if colour != current:
                line += COLOURS[colour]
                current = colour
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
        sys.stdout.write('\x1b[?25l\x1b[2J')
        tick = 0
        while True:
            sys.stdout.write('\x1b[H' + frame(tick))
            sys.stdout.flush()
            time.sleep(0.35)
            tick += 1
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
