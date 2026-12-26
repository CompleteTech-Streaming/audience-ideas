#!/usr/bin/env python3
"""A tiny winter concert for the terminal."""
import argparse
import sys
import time

RESET = '\033[0m'
COLORS = {'snow': '\033[38;5;153m', 'gold': '\033[38;5;221m',
          'fox': '\033[38;5;215m', 'coat': '\033[38;5;110m',
          'stage': '\033[38;5;180m'}


def tint(text, color):
    return COLORS[color] + text + RESET


def picture(frame=0):
    """Return a complete frame, including color resets on every line."""
    flakes = ['  *       .       *        .       *        .       *',
              '     .       *       .        *       .        *']
    notes = ['       ♪             ♫             ♪             ♫',
             '       ♫             ♪             ♫             ♪']
    lines = [
        ('snow', '╭────────────────────────────────────────────────────────╮'),
        ('snow', flakes[frame % 2].ljust(57)),
        ('gold', '                THE WINTER QUARTET'),
        ('gold', notes[frame % 2]),
        ('fox',  r'     /\_/\       /\_/\       /\_/\       /\_/\ '),
        ('fox',  '    ( o.o )     ( o.o )     ( o.o )     ( o.o )'),
        ('fox',  '    /  ^  \\     /  ^  \\     /  ^  \\     /  ^  \\'),
        ('coat', '   /| ◆◆ |\\   /| ◆◆ |\\   /| ◆◆ |\\   /| ◆◆ |\\'),
        ('coat', '  / | ◆◆ | \\ / | ◆◆ | \\ / | ◆◆ | \\ / | ◆◆ | \\'),
        ('stage','    | 8/ |     | 8/ |     | 8/ |     |  ♫  |'),
        ('stage','    |    /      |    /      |    /      | /‾\\ |'),
        ('stage','    |___/       |___/       |___/       |(   )|'),
        ('stage','     / \\         / \\         / \\       | \\_/ |'),
        ('stage','    /___\\       /___\\       /___\\      /  |  \\'),
        ('snow', '     violin       violin       viola       cello'),
        ('snow', '  ❄         ❄         ❄         ❄         ❄         ❄'),
        ('snow', '╰────────────────────────────────────────────────────────╯'),
    ]
    return '\n'.join(tint(line, color) for color, line in lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write('\033[?25l')
        frame = 0
        while True:
            sys.stdout.write('\033[H\033[2J' + picture(frame) + '\n')
            sys.stdout.flush()
            frame += 1
            time.sleep(0.7)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
