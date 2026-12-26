#!/usr/bin/env python3
"""A little otter's journey across a frozen river."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\033[0m"
COLORS = {"sky": "\033[38;5;153m", "snow": "\033[38;5;255m",
          "ice": "\033[38;5;117m", "dark": "\033[38;5;67m",
          "otter": "\033[38;5;180m", "accent": "\033[38;5;229m"}


def frame(step=0):
    """Return a complete coloured frame, with all drawing clipped to the canvas."""
    canvas = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for offset, char in enumerate(text):
                if 0 <= x + offset < WIDTH:
                    canvas[y][x + offset] = (char, color)

    put(2, 0, ' *       .            *          .           *', 'accent')
    put(3, 1, 'THE GREAT OTTER SLIDE', 'snow')
    put(43, 1, '.      *', 'accent')
    put(2, 3, '       /\\        .             /\\       /\\', 'snow')
    put(2, 4, '  /\\  /  \\    /\\       /\\     /  \\  /\\ /  \\', 'snow')
    put(0, 5, ' /  \\/    \\__/  \\_____/  \\___/    \\/  V    \\____', 'snow')
    put(0, 6, '    *    /\\       *        /\\       *       /\\', 'dark')
    put(0, 7, '  /\\    /##\\    /\\        /##\\    /\\       /##\\', 'dark')
    put(0, 8, ' /##\\    ||    /##\\        ||    /##\\       ||', 'dark')
    put(0, 9, ' _||_____||_____||_________||_____||________||_____________', 'snow')
    put(0, 10, '  ~     .       ~         .       ~       .       ~', 'ice')
    x = 6 + (step % 30)
    put(x, 11, '  _     _', "otter")
    put(x, 12, ' (o\\___/ )__', "otter")
    put(x, 13, '  \\  .  _  _`-.__', "otter")
    put(x, 14, '   `---( )------\\~', "otter")
    put(0, 15, '   ____       ____        ____       ____       ____', 'ice')
    put(0, 16, '  ~    ~  .  ~    ~  .  ~    ~  .  ~    ~  .  ~', 'ice')
    put(2, 17, 'A little glide through the winter  *  Ctrl+C to quit', 'snow')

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
        print(frame(12))
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        step = 0
        while True:
            sys.stdout.write('\033[H' + frame(step))
            sys.stdout.flush()
            step += 1
            time.sleep(0.12)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
