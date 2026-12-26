"""A tiny post office, animated entirely with terminal text."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = '\x1b[0m'
COLORS = {'wall': '\x1b[38;5;230m', 'gold': '\x1b[38;5;221m',
          'blue': '\x1b[38;5;117m', 'pink': '\x1b[38;5;217m',
          'green': '\x1b[38;5;151m', 'belt': '\x1b[38;5;109m',
          'dim': '\x1b[38;5;245m'}


def picture(tick=0):
    """Return a fixed-size coloured frame; tick advances the belt."""
    cells = [[(' ', 'wall') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color='wall'):
        if 0 <= y < HEIGHT:
            for offset, char in enumerate(text):
                if 0 <= x + offset < WIDTH:
                    cells[y][x + offset] = (char, color)

    put(2, 0, '✦  THE PARCEL POST  ✦', 'gold')
    put(39, 0, 'OPEN  •  *  •', 'green')
    put(1, 1, '┌' + '─' * 56 + '┐', 'dim')
    for y in range(2, 16):
        put(1, y, '│', 'dim')
        put(58, y, '│', 'dim')
    put(1, 16, '└' + '─' * 56 + '┘', 'dim')
    put(5, 2, '·  ✦  ·  ✦  ·', 'pink')
    put(39, 2, '·  ✦  ·  ✦  ·', 'pink')
    put(5, 3, '╭────────────╮', 'blue')
    put(5, 4, '│  POST  ✉   │', 'blue')
    put(5, 5, '╰────────────╯', 'blue')
    put(25, 3, 'TODAY\'S DELIVERIES', 'gold')
    put(25, 4, 'little things, big smiles', 'wall')
    put(48, 6, '╭────╮', 'green')
    put(48, 7, '│ ✦  │', 'green')
    put(48, 8, '╰─┬──╯', 'green')
    put(4, 8, 'all aboard!', 'pink')
    put(8, 9, '↘', 'pink')
    # Parcels wrap around the belt. Clipping keeps them inside the frame.
    for start, color, label in [(12, 'gold', '✦'), (30, 'pink', '♥'), (46, 'blue', '✉')]:
        x = 3 + ((start - 3 + tick) % 49)
        for y, row in [(9, '┌─────┐'), (10, '│  ' + label + '  │'), (11, '└─────┘')]:
            for i, char in enumerate(row):
                if 3 <= x + i <= 56:
                    put(x + i, y, char, color)
    put(3, 12, '╔' + '═' * 52 + '╗', 'belt')
    rollers = ''.join('●' if (x + tick) % 6 == 0 else '─' for x in range(52))
    put(3, 13, '║' + rollers + '║', 'belt')
    put(3, 14, '╚' + '═' * 52 + '╝', 'belt')
    put(7, 15, '┴', 'dim')
    put(51, 15, '┴', 'dim')
    put(3, 17, 'sending a little joy  →  →  →', 'gold')
    lines = []
    for row in cells:
        line, current = '', None
        for char, color in row:
            if color != current:
                line += COLORS[color]
                current = color
            line += char
        lines.append(line.rstrip() + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description='Watch parcels travel through a tiny post office.')
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write('\x1b[?25l\x1b[2J')
        tick = 0
        while True:
            sys.stdout.write('\x1b[H' + picture(tick))
            sys.stdout.flush()
            tick += 1
            time.sleep(0.18)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
