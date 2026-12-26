"""A little winter harbour, drawn with ANSI colours."""

import argparse
import sys
import time

RESET = '\x1b[0m'
CYAN = '\x1b[36m'
BLUE = '\x1b[34m'
WHITE = '\x1b[37m'
DIM = '\x1b[2;37m'
GOLD = '\x1b[93m'
LIGHTS = ('\x1b[91m', '\x1b[93m', '\x1b[96m', '\x1b[92m')

# The boats are moored fast in the ice, beneath a snowy shoreline.
SCENE = (
    '                F R O S T   H A R B O U R',
    '     .       *          .              *        .',
    '                         _..._',
    '       .                /     \\        .',
    '                       |  .  * |',
    '    *                   \\_..._/                 *',
    '          +                        +',
    '          |\\        .              |\\',
    '        o | o                     o | o',
    '      o   |   o       +         o   |   o',
    '    o     |     o     |\\      o     |     o',
    '   /o_o_o_o_o_o_o\\    | o    /o_o_o_o_o_o_o\\',
    '   \\____________/  o_|_o    \\____________/',
    '  __\\__________/___\\___/_____\\__________/____',
    ' ~  ~  /___  ~  ~  /  ~  ~  ___\\  ~  ~  ~  ~',
    '   *     \\     .       /  __ .       *',
    '      ~~~~~~  frozen & glowing  ~~~~~~',
)


def render(frame=0):
    """Return one complete scene; the phase changes only the lights."""
    lines = []
    light = 0
    for row, line in enumerate(SCENE):
        base = GOLD if row == 0 else (BLUE if row >= 13 else WHITE)
        parts = [base]
        for char in line:
            if char == 'o' and 7 <= row <= 12:
                parts.append(LIGHTS[(light + frame) % len(LIGHTS)] + char + base)
                light += 1
            elif char in '*.' and row < 7:
                parts.append((GOLD if (frame + row) % 2 else DIM) + char + base)
            elif char in '~' and row >= 13:
                parts.append(CYAN + char + base)
            else:
                parts.append(char)
        lines.append(''.join(parts) + RESET)
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args(argv)
    if args.once:
        print(render())
        return
    try:
        sys.stdout.write('\x1b[?25l\x1b[2J')
        frame = 0
        while True:
            sys.stdout.write('\x1b[H' + render(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(0.45)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
