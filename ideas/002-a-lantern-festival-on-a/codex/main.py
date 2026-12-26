#!/usr/bin/env python3
"""A little lantern festival on a frozen lake."""
import argparse
import sys
import time

WIDTH, HEIGHT = 59, 18
RESET = '\x1b[0m'
COLORS = {
    'sky': '\x1b[38;5;110m', 'star': '\x1b[38;5;230m',
    'snow': '\x1b[38;5;195m', 'pine': '\x1b[38;5;73m',
    'ice': '\x1b[38;5;109m', 'gold': '\x1b[38;5;221m',
    'amber': '\x1b[38;5;214m', 'rose': '\x1b[38;5;210m',
    'dim': '\x1b[38;5;67m',
}


class Canvas:
    def __init__(self):
        self.cells = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(self, x, y, text, color):
        if not 0 <= y < HEIGHT:
            return
        for offset, char in enumerate(text):
            column = x + offset
            if 0 <= column < WIDTH and char != ' ':
                self.cells[y][column] = (char, color)

    def render(self):
        lines = []
        for row in self.cells:
            parts, previous = [], None
            for char, color in row:
                if color != previous:
                    parts.append(COLORS[color])
                    previous = color
                parts.append(char)
            lines.append(''.join(parts).rstrip() + RESET)
        return '\n'.join(lines)


def picture(frame=0):
    c = Canvas()
    for i, (x, y) in enumerate([(3, 1), (12, 3), (20, 1), (30, 2),
                                  (39, 1), (48, 3), (55, 1), (25, 4)]):
        c.put(x, y, '✦' if (frame // 4 + i) % 3 == 0 else '·', 'star')
    c.put(4, 2, '☾', 'star')
    c.put(18, 2, 'L A N T E R N   L A K E', 'snow')
    # A pair of floating lanterns lights the sky above the lake.
    for x in (7, 45):
        c.put(x, 4, "┌─┐", "rose")
        c.put(x, 5, "└✦┘", "gold")
    # Mountains and a dark line of snowy firs surround the lake.
    c.put(0, 6, r'       /\        /\          /\          /\ ', 'dim')
    c.put(0, 7, r'  /\  /  \  /\  /  \   /\  /  \    /\  /  \   /\ ', 'snow')
    c.put(0, 8, r' /  \/    \/  \/    \_/  \/    \__/  \/    \_/  \ ', 'dim')
    c.put(0, 9, '♠  ♠ ♠   ♠  ♠  ♠ ♠    ♠ ♠  ♠   ♠ ♠  ♠  ♠   ♠ ♠  ♠', 'pine')
    c.put(0, 10, '~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~', 'snow')
    c.put(0, 11, '    ~        ~              ~          ~          ~', 'ice')
    c.put(0, 14, '  ~       ~        ~             ~        ~          ~', 'ice')
    c.put(0, 17, '   ✧       a little light in the winter night       ✧', 'snow')
    # Paper lanterns rest on the ice; their warm reflections shimmer below.
    for i, x in enumerate((9, 22, 35, 48)):
        glow = 'gold' if (frame // 3 + i) % 2 == 0 else 'amber'
        c.put(x, 10, '┌─┐', 'rose')
        c.put(x, 11, '│✦│', glow)
        c.put(x, 12, '└─┘', 'rose')
        c.put(x, 13, ' ║ ', glow)
        c.put(x - 1, 15, ' ─' if (frame // 3 + i) % 2 else ' ──', 'ice')
    c.put(18, 16, '  ~    ~     ~    ~', 'dim')
    return c.render()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write('\x1b[?25l\x1b[2J')
        frame = 0
        while True:
            sys.stdout.write('\x1b[H' + picture(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(0.2)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
