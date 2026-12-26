#!/usr/bin/env python3
"""A little bakery stall on a snowy market evening."""
import argparse
import itertools
import sys
import time

RESET = '\033[0m'
BLUE = '\033[94m'
SNOW = '\033[97m'
WOOD = '\033[33m'
RED = '\033[31m'
GOLD = '\033[93m'
FIRE = '\033[91m'
GREEN = '\033[32m'


def render(frame=0):
    """Return one complete, coloured frame, with no cursor controls."""
    flakes = [
        '   *          .             *          .        *',
        '       .           *             .          *',
        '  .         *           .             *        .',
        '      *          .           *          .',
    ]
    flame = [' ** ', ' ^^ ', ' ~~ '][frame % 3]
    lines = [
        (BLUE, flakes[frame % len(flakes)]),
        (SNOW, '             .-~~~~~~~~~~~~~~~~~~~~-.'),
        (WOOD, '            /  /  /  /  /  /  /  /  \\'),
        (RED,  '           /__/__/__/__/__/__/__/__/__\\'),
        (GOLD, '           |  *  GINGERBREAD  *       |'),
        (WOOD, '           |--------------------------|'),
        (WOOD, '           |   .-.-.     .--------.   |'),
        (WOOD, '           |  ( o o )    |  OVEN  |   |'),
        (WOOD, '           |   | : |     | .----. |   |'),
        (WOOD, '           |  /| : |\\    | |' + flame + '| |   |'),
        (WOOD, '           |   /   \\     | \'----\' |   |'),
        (WOOD, '           |  cookies    |________|   |'),
        (GOLD, '        ___|__________________________|___'),
        (RED,  '       /  *   +   *   +   *   +   *    /|'),
        (WOOD, '      /_______________________________/ |'),
        (GREEN,'      |   Warm wishes & sweet treats  | /'),
        (SNOW, '  ____|_______________________________|/_______  *'),
        (BLUE, '     .       *          .         *        .'),
    ]
    # Colour the oven glow separately while keeping its width unchanged.
    result = []
    for colour, line in lines:
        if flame in line:
            line = line.replace(flame, FIRE + flame + colour)
        result.append(colour + line + RESET)
    return '\n'.join(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(render())
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        for frame in itertools.count():
            sys.stdout.write('\033[H' + render(frame) + '\n')
            sys.stdout.flush()
            time.sleep(0.4)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
