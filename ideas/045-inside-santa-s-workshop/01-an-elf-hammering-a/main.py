#!/usr/bin/env python3
"""A tiny, animated corner of Santa's workshop."""
import argparse
import sys
import time

RESET = '\033[0m'
COLORS = {'wall': '\033[38;5;180m', 'gold': '\033[38;5;220m',
          'green': '\033[38;5;77m', 'red': '\033[38;5;203m',
          'wood': '\033[38;5;173m', 'light': '\033[38;5;230m',
          'steel': '\033[38;5;250m'}
WIDTH, HEIGHT = 58, 17


def frame(raised=True):
    """Build one frame on a bounded canvas, then encode it in ANSI color."""
    chars = [[' '] * WIDTH for _ in range(HEIGHT)]
    colors = [['wall'] * WIDTH for _ in range(HEIGHT)]

    def put(x, y, text, color='wall'):
        for offset, char in enumerate(text):
            px = x + offset
            if 0 <= px < WIDTH and 0 <= y < HEIGHT:
                chars[y][px] = char
                colors[y][px] = color

    put(0, 0, '╭──────────────── SANTA\'S WORKSHOP ─────────────────╮', 'gold')
    put(0, 1, '│  *      make a little magic      *                │', 'wall')
    put(0, 2, '│                                                  │')
    put(0, 3, '│    .--.                            .--------.    │')
    put(0, 4, '│   /____\\      TOYS IN PROGRESS    |  *  *  |    │', 'gold')
    put(0, 5, '│    |  |                            |___*____|    │')
    put(0, 6, '│                                                  │')
    put(0, 7, '│                                                  │')
    put(0, 8, '│                                                  │')
    put(0, 9, '│                                                  │')
    put(0, 10,'│                                                  │')
    put(0, 11,'│                                                  │')
    put(0, 12,'│                                                  │')
    put(0, 13,'│                                                  │')
    put(0, 14,'│                                                  │')
    put(0, 15,'│                                                  │')
    put(0, 16,'╰──────────────────────────────────────────────────╯', 'gold')
    # The elf leans over the workbench.
    put(8, 6, '  /\\', 'red')
    put(8, 7, ' /__\\', 'red')
    put(8, 8, ' (•‿•)', 'light')
    put(8, 9, ' /|★|', 'green')
    put(8, 10, '/ | |', 'green')
    put(8, 11, '  / \\', 'green')
    put(8, 12, ' _/  \\_', 'red')
    # A wooden rocking horse, complete with ears, mane and rocker.
    put(34, 7, ' /\\,,/\\', 'wood')
    put(34, 8, '(  •  >', 'wood')
    put(27, 9, '  ____/ /', 'wood')
    put(27, 10, ' /      /', 'wood')
    put(27, 11, '/_/|  |\\', 'wood')
    put(27, 12, '   |  |', 'wood')
    put(26, 13, '  \\________/', 'wood')
    put(20, 14, '╞══════════════════════════╡', 'wood')
    put(21, 15, '│                        │', 'wood')
    if raised:
        put(16, 7, '[===]', 'steel')
        put(19, 8, '/', 'wood')
        put(14, 9, '───/', 'green')
        put(17, 12, 'tap!', 'gold')
    else:
        put(15, 9, '──────', 'green')
        put(21, 9, '\\', 'wood')
        put(22, 10, '[===]', 'steel')
        put(27, 9, '✦', 'gold')
        put(17, 12, 'TAP!', 'gold')

    lines = []
    for row, shades in zip(chars, colors):
        line, previous = '', None
        # Drop unused right padding so the picture is compact.
        end = len(''.join(row).rstrip())
        for char, shade in zip(row[:end], shades[:end]):
            if shade != previous:
                line += COLORS[shade]
                previous = shade
            line += char
        lines.append(line + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(frame(False))
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        while True:
            for raised in (True, False):
                sys.stdout.write('\033[H' + frame(raised) + '\n')
                sys.stdout.flush()
                time.sleep(0.45)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
