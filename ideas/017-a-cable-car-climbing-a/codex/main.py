"""A little cable car journey through the evening mountains."""
import argparse
import math
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = "\x1b[0m"
# Foreground and background are 256-colour terminal palette entries.
SKY = [17, 17, 18, 18, 54, 54, 90, 90, 131, 131, 173, 173, 209, 209, 216, 216, 223, 223]


def render_frame(progress=0.5):
    """Return a complete, exactly 60 by 18 ANSI-coloured frame."""
    cells = [[(' ', 255, SKY[y]) for x in range(WIDTH)] for y in range(HEIGHT)]

    def put(x, y, ch, fg=255, bg=None):
        if 0 <= x < WIDTH and 0 <= y < HEIGHT:
            cells[y][x] = (ch, fg, cells[y][x][2] if bg is None else bg)

    def ridge(points, colour):
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            for x in range(x1, x2 + 1):
                top = round(y1 + (y2 - y1) * (x - x1) / (x2 - x1))
                for y in range(top, HEIGHT):
                    put(x, y, ' ', colour, colour)

    # Stars, a fading sun, and overlapping mountain silhouettes.
    for x, y in [(4, 1), (13, 3), (22, 1), (35, 2), (47, 1), (56, 2)]:
        put(x, y, '·', 230)
    for x, y, ch in [(42, 5, '▄'), (43, 5, '▄'), (41, 6, ' '),
                     (42, 6, ' '), (43, 6, ' '), (44, 6, ' ')]:
        put(x, y, ch, 223, 216)
    ridge([(0, 13), (10, 8), (18, 12), (30, 6), (40, 12), (49, 7), (59, 12)], 60)
    ridge([(0, 15), (12, 12), (20, 15), (34, 10), (44, 14), (54, 9), (59, 11)], 60 + 1)
    ridge([(0, 17), (10, 15), (19, 17), (29, 14), (38, 16), (49, 13), (59, 15)], 17)

    # Small snowy crests and foreground firs give the ridges some texture.
    for x, y, ch in [(9, 8, '╱'), (10, 8, '▲'), (11, 8, '╲'),
                     (29, 6, '╱'), (30, 6, '▲'), (31, 6, '╲'),
                     (48, 7, '╱'), (49, 7, '▲'), (50, 7, '╲')]:
        put(x, y, ch, 188)
    for x, y in [(3, 15), (7, 15), (42, 14), (46, 13), (56, 14)]:
        put(x, y, '♠', 108, 17)

    # The cable rises from left to right; the gondola hangs below it.
    for x in range(2, 58):
        y = round(13 - (x - 2) * 10 / 55)
        put(x, y, '─', 252)
    put(57, 3, '◆', 230)
    p = max(0.0, min(1.0, progress))
    x = round(5 + p * 47)
    y = round(13 - (x - 2) * 10 / 55)
    put(x, y, '●', 230)
    put(x, y + 1, '│', 230)
    for dx, ch in enumerate('╭─────╮', -3):
        put(x + dx, y + 2, ch, 230, 124)
    for dx, ch in enumerate('│▣ ▣ ▣│', -3):
        put(x + dx, y + 3, ch, 230, 124)
    for dx, ch in enumerate('╰─────╯', -3):
        put(x + dx, y + 4, ch, 230, 124)
    for x, ch in enumerate('  D U S K   E X P R E S S'):
        put(x, 0, ch, 230)
    for x, ch in enumerate('  up into the evening  ✦'):
        put(x, 17, ch, 188, 17)

    lines = []
    for row in cells:
        line = []
        previous = None
        for ch, fg, bg in row:
            if (fg, bg) != previous:
                line.append(f'\x1b[38;5;{fg};48;5;{bg}m')
                previous = (fg, bg)
            line.append(ch)
        lines.append(''.join(line) + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(render_frame())
        return
    try:
        sys.stdout.write('\x1b[?25l\x1b[2J')
        start = time.monotonic()
        while True:
            # A gentle round trip, with no jump at either end.
            progress = (1 - math.cos((time.monotonic() - start) * math.pi / 14)) / 2
            sys.stdout.write('\x1b[H' + render_frame(progress))
            sys.stdout.flush()
            time.sleep(0.12)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\x1b[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
