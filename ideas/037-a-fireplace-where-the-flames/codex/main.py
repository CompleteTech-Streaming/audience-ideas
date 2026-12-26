"""A little hearth with a message written in its flames."""
import argparse
import sys
import time

RESET = '\033[0m'
GOLD = '\033[38;5;220m'
AMBER = '\033[38;5;208m'
RED = '\033[38;5;160m'
STONE = '\033[38;5;180m'
DIM = '\033[38;5;137m'
CREAM = '\033[38;5;230m'
MESSAGE = 'Merry Christmas'


def frame(tick, revealed):
    """Return a complete, bounded picture; tick changes the flicker."""
    n = max(0, min(len(MESSAGE), revealed))
    message = MESSAGE[:n].center(26)
    flicker = tick % 3
    sparks = ('    ·       ✦        ·    ', '  ·       ·       ✦       ', '      ✦       ·       ·   ')[flicker]
    fire = (
        ('       )   (    )   (       ', '     (  )  (  )   (  )      ', '      )  (   )  (   )       '),
        ('     (  )  (  )   (  )      ', '      )  (   )  (   )       ', '       )   (    )   (       '),
        ('      )  (   )  (   )       ', '       )   (    )   (       ', '     (  )  (  )   (  )      '),
    )[flicker]
    lines = [
        (DIM,   '       ✦                                  ✦'),
        (STONE, '   ╔════════════════════════════════════════════════╗'),
        (STONE, '   ║    ❄         THE CHRISTMAS HEARTH         ❄    ║'),
        (STONE, '   ╚══════╦══════════════════════════════════╦══════╝'),
        (STONE, '          ║                                  ║'),
        (STONE, '          ║' + GOLD + sparks.center(34) + STONE + '║'),
        (STONE, '          ║' + AMBER + fire[0].center(34) + STONE + '║'),
        (STONE, '          ║' + GOLD + ('  ♨ ' + message + ' ♨  ').center(34) + STONE + '║'),
        (STONE, '          ║' + AMBER + fire[1].center(34) + STONE + '║'),
        (STONE, '          ║' + RED + fire[2].center(34) + STONE + '║'),
        (STONE, '          ║' + AMBER + r'    /\/\  /\/\  /\/\  /\/\    '.center(34) + STONE + '║'),
        (STONE, '          ║' + RED + r'   /____\/____\/____\/____\   '.center(34) + STONE + '║'),
        (STONE, '          ║' + DIM + '    ╲══════╱  ╲══════╱    '.center(34) + STONE + '║'),
        (STONE, '          ╚══════════════════════════════════╝'),
        (STONE, '       ╔════════════════════════════════════════╗'),
        (STONE, '       ╚════════════════════════════════════════╝'),
        (CREAM, '               a little warmth for you'),
    ]
    return '\n'.join(color + line + RESET for color, line in lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print the finished picture')
    args = parser.parse_args()
    if args.once:
        print(frame(0, len(MESSAGE)))
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        tick = 0
        while True:
            # A fresh letter every four frames, then linger before beginning again.
            phase = tick % ((len(MESSAGE) + 8) * 4)
            sys.stdout.write('\033[H' + frame(tick, min(len(MESSAGE), phase // 4)) + '\n')
            sys.stdout.flush()
            tick += 1
            time.sleep(0.18)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
