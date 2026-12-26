"""A tiny, ever-growing Christmas tree farm for the terminal."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = '\033[0m'
COLORS = {'snow': '\033[97m', 'dim': '\033[2;37m', 'sky': '\033[36m',
          'green': '\033[32m', 'pine': '\033[92m', 'wood': '\033[33m',
          'gold': '\033[93m', 'red': '\033[91m', 'blue': '\033[96m'}


class Canvas:
    def __init__(self):
        self.cells = [[(' ', '') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(self, x, y, text, color=''):
        for i, ch in enumerate(text):
            if 0 <= x + i < WIDTH and 0 <= y < HEIGHT:
                self.cells[y][x + i] = (ch, color)

    def render(self):
        lines = []
        for row in self.cells:
            out, current = [], ''
            for ch, color in row:
                if color != current:
                    out.append(COLORS.get(color, RESET))
                    current = color
                out.append(ch)
            if current:
                out.append(RESET)
            lines.append(''.join(out).rstrip())
        return '\n'.join(lines)


def tree(canvas, x, base, height, phase, seed):
    """Draw a triangular evergreen; mature trees acquire blinking bulbs."""
    canvas.put(x, base, '│', 'wood')
    for level in range(height):
        y = base - 1 - level
        half = height - level - 1
        for dx in range(-half, half + 1):
            edge = abs(dx) == half
            char = '/' if edge and dx < 0 else '\\' if edge and dx > 0 else '▲' if half == 0 else '♠'
            color = 'pine' if (dx + level + seed) % 3 == 0 else 'green'
            if height >= 4 and not edge and (dx * 3 + level * 5 + seed) % 7 == 0:
                char = '●' if (phase + dx + level + seed) % 3 else '·'
                color = ('gold', 'red', 'blue')[(dx + level + seed) % 3]
            canvas.put(x + dx, y, char, color)
    if height >= 5:
        canvas.put(x, base - height - 1, '✦', 'gold')


def scene(frame=0, finished=False):
    c = Canvas()
    c.put(2, 0, '✦  EVERGREEN HOLLOW', 'gold')
    c.put(40, 0, 'TREE FARM  ✦', 'snow')
    c.put(2, 1, '────────────────────────────────────────────────────────', 'dim')
    for x, y in [(5, 3), (14, 5), (23, 3), (33, 4), (44, 3), (54, 5), (3, 8), (57, 9)]:
        c.put(x, y, '·' if (frame + x) % 3 else '✧', 'dim')
    c.put(47, 4, '☾', 'gold')
    c.put(2, 14, '─┬─────┬─────┬─────┬─────┬─────┬─────┬─────┬─────┬─────┬', 'wood')
    c.put(2, 15, '~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~', 'snow')
    c.put(4, 16, '❄  grown with a little winter magic', 'sky')
    c.put(45, 16, '✦  ✦  ✦', 'gold')
    c.put(2, 17, 'Ctrl+C to leave the farm', 'dim')
    # Different planting times make the grove grow in a gentle wave.
    for x, base, max_height, seed in [(9, 14, 4, 1), (21, 14, 6, 2),
                                       (36, 14, 5, 3), (50, 14, 4, 4)]:
        height = max_height if finished else min(max_height, 1 + max(0, frame - seed * 2) // 3)
        tree(c, x, base, height, frame, seed)
    return c.render()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print the fully grown farm and exit')
    args = parser.parse_args(argv)
    if args.once:
        print(scene(finished=True))
        return
    try:
        sys.stdout.write('\033[2J\033[?25l')
        frame = 0
        while True:
            sys.stdout.write('\033[H' + scene(frame) + '\033[J')
            sys.stdout.flush()
            time.sleep(0.3)
            frame += 1
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
