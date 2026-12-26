#!/usr/bin/env python3
"""A tiny winter's night, drawn entirely with terminal text."""
import argparse
import itertools
import sys
import time

RESET = '\033[0m'
BLUE = '\033[38;5;117m'
WHITE = '\033[38;5;255m'
GOLD = '\033[38;5;220m'
RED = '\033[38;5;203m'
DIM = '\033[38;5;110m'

# The flakes travel downward; the counter advances when one reaches the snow.
FLAKES = ((4, 0), (15, 5), (28, 2), (39, 7), (51, 3), (56, 9), (8, 8), (23, 3), (48, 0), (54, 2))
WIDTH = 60


def frame(tick):
    """Return one complete, 60-column by 18-line picture."""
    tick = max(0, tick)
    sky = [[' ' for _ in range(WIDTH)] for _ in range(10)]
    for x, offset in FLAKES:
        y = (tick + offset) % 10
        sky[y][x] = '*' if (tick + offset) % 2 else '·'
    count = sum((tick + offset) // 10 for _, offset in FLAKES)
    lines = [BLUE + ''.join(row).rstrip() + RESET for row in sky]
    # Place the sheep and its little thought in front of the falling snow.
    lines[1] = BLUE + ''.join(sky[1][:30]) + GOLD + '  *  count the snowflakes' + RESET
    lines[3] = BLUE + ''.join(sky[3][:27]) + GOLD + f'  {min(count, 999999):>3} flakes... and counting!' + RESET
    lines[4] = BLUE + ''.join(sky[4][:16]) + WHITE + '       .-~~~-.   ' + RESET
    lines[5] = BLUE + ''.join(sky[5][:16]) + WHITE + '    .-(       )-. ' + RESET
    lines[6] = BLUE + ''.join(sky[6][:16]) + WHITE + '   (   .-"""-.   )' + RESET
    lines[7] = BLUE + ''.join(sky[7][:16]) + WHITE + '  (   /  o o  \\   )' + RESET
    lines[8] = BLUE + ''.join(sky[8][:16]) + WHITE + '   ' + ' ' + RED + '~~~~' + WHITE + '|  ^  |' + RED + '~~~~' + WHITE + ' )' + RESET
    lines[9] = BLUE + ''.join(sky[9][:16]) + WHITE + '    ( ' + RED + '====' + WHITE + '\\  u  /' + RED + '==' + WHITE + ' )' + RESET
    lines.extend([
        WHITE + '                     `-._' + RED + '||' + WHITE + '`---\'-._.-\'' + RESET,
        WHITE + '                         ' + RED + '||' + WHITE + '  | |  | |' + RESET,
        WHITE + '                         ' + RED + '||' + WHITE + '  |_|  |_|' + RESET,
        DIM + '      .      .           ' + RED + '~~' + DIM + '          .       .' + RESET,
        BLUE + '  ______________________________________________________' + RESET,
        WHITE + '        a quiet night, one flake at a time' + RESET,
        DIM + '                 Ctrl+C to wander home' + RESET,
        '',
    ])
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description='Watch a sheep count snowflakes.')
    parser.add_argument('--once', action='store_true', help='print one finished picture')
    args = parser.parse_args(argv)
    if args.once:
        print(frame(0))
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        for tick in itertools.count():
            sys.stdout.write('\033[H' + frame(tick) + '\033[J')
            sys.stdout.flush()
            time.sleep(0.35)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
