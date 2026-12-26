"""A badger bakes five-point star cookies, one tray at a time, in the terminal."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
LOOP = 120          # frames per baking batch
DELAY = 0.12        # seconds between frames
ONCE_FRAME = 100    # the finished picture that --once prints
RESET = '\033[0m'
HIDE, SHOW, HOME, CLEAR_EOL = '\033[?25l', '\033[?25h', '\033[H', '\033[K'

COLOURS = {
    'fur': '\033[90m', 'white': '\033[97m', 'tan': '\033[33m',
    'eye': '\033[1;97m', 'nose': '\033[95m', 'steel': '\033[37m',
    'wood': '\033[38;5;94m', 'dim': '\033[2;37m', 'gold': '\033[93m',
    'dough': '\033[97m', 'light': '\033[33m', 'golden': '\033[93m',
    'orange': '\033[38;5;208m', 'red': '\033[91m', 'cyan': '\033[96m',
    'fire': '\033[91m', 'ember': '\033[38;5;214m', 'oven': '\033[38;5;208m',
    'counter': '\033[38;5;94m', 'steam': '\033[2;37m',
}

BADGER = [
    '  KK     KK  ',
    ' KKKKKKKKKKK ',
    'KKKWWWWWWWKKK',
    'KKEKWWWWWKEKK',
    'KKKKWWNWWKKKK',
    ' KKKWWWWWKKK ',
    '  WWWWWWWWW  ',
    '  TTTTTTTTT  ',
]
BADGER_COLOURS = {'K': 'fur', 'W': 'white', 'T': 'tan'}
STAR = ['  X  ', 'XXXXX', 'XX XX']
MESSAGES = [
    (0, 'Preheating, the oven hums!'),
    (6, 'Watch those points!'),
    (70, 'Ta-da! Five points each!'),
    (110, 'Sprinkles, just a pinch!'),
]


class Canvas:
    def __init__(self):
        self.cells = [[(' ', '')] * WIDTH for _ in range(HEIGHT)]

    def put(self, x, y, text, colour=''):
        for i, ch in enumerate(text):
            if 0 <= x + i < WIDTH and 0 <= y < HEIGHT:
                self.cells[y][x + i] = (ch, colour)

    def lines(self):
        result = []
        for row in self.cells:
            while row and row[-1] == (' ', ''):
                row = row[:-1]
            parts, current = [], ''
            for ch, colour in row:
                if colour != current:
                    parts.append(COLOURS.get(colour, RESET))
                    current = colour
                parts.append(ch)
            parts.append(RESET)
            result.append(''.join(parts))
        return result


def message(local):
    text = MESSAGES[0][1]
    for start, line in MESSAGES:
        if local >= start:
            text = line
    return text


def draw_badger(c, t):
    blink = t % 37 < 2
    for y, row in enumerate(BADGER):
        for x, ch in enumerate(row):
            if ch == ' ':
                continue
            if ch == 'E':
                c.put(1 + x, 5 + y, '-' if blink else '•', 'eye')
            elif ch == 'N':
                c.put(1 + x, 5 + y, '●', 'nose')
            else:
                c.put(1 + x, 5 + y, '█', BADGER_COLOURS[ch])
    row = 6 if (t // 6) % 2 == 0 else 5
    c.put(14, row, '══▭', 'wood')


def draw_bubble(c, local):
    text = message(local).center(27)
    c.put(14, 2, '╭' + '─' * 27 + '╮', 'dim')
    c.put(14, 3, '│' + text + '│', 'dim')
    c.put(14, 4, '╰' + '─' * 27 + '╯', 'dim')


def draw_oven(c, t):
    x0 = 44
    c.put(x0, 4, '┌' + '─' * 13 + '┐', 'steel')
    c.put(x0, 5, '│┌' + '─' * 11 + '┐│', 'steel')
    glow = '░▒▓█▓▒'
    for y in (6, 7, 8):
        c.put(x0, y, '││', 'steel')
        for i in range(11):
            ch = glow[(i + y + t // 2) % len(glow)]
            c.put(x0 + 2 + i, y, ch, 'fire' if (i + t // 3) % 2 else 'ember')
        c.put(x0 + 13, y, '││', 'steel')
    c.put(x0, 9, '│└' + '─' * 11 + '┘│', 'steel')
    c.put(x0, 10, '│', 'steel')
    c.put(x0 + 2, 10, '●', 'steel')
    c.put(x0 + 4, 10, '▬' * 7, 'steel')
    c.put(x0 + 12, 10, '●', 'steel')
    c.put(x0 + 14, 10, '│', 'steel')
    c.put(x0, 11, '└' + '─' * 13 + '┘', 'steel')


def draw_steam(c, t):
    for k in range(4):
        phase = (t // 3 + k) % 3
        if phase < 2:
            c.put(46 + k * 3, 3 - phase, '~', 'steam')


def draw_star(c, x, y, stage):
    glyph = '☆' if stage == 0 else '★'
    colour = ('dough', 'light', 'golden', 'orange')[stage]
    for dy, row in enumerate(STAR):
        for dx, ch in enumerate(row):
            if ch == 'X':
                c.put(x + dx, y + dy, glyph, colour)
    if stage == 3:
        c.put(x + 1, y + 1, '•', 'red')
        c.put(x + 3, y + 1, '•', 'cyan')


def draw_twinkles(c, t):
    for k, (x, y) in enumerate([(3, 2), (9, 3), (1, 4), (12, 2)]):
        if (t // 8 + k) % 3:
            c.put(x, y, '✦' if k % 2 else '·', 'gold' if k % 2 else 'dim')


def draw_tray(c, local):
    c.put(15, 12, '╞' + '═' * 25 + '╡', 'steel')
    for i in range(4):
        start = 6 + 10 * i
        if local >= start:
            draw_star(c, 17 + 6 * i, 9, min(3, (local - start) // 11))


def draw_footer(c, local, hint):
    c.put(0, 13, '▄' * WIDTH, 'counter')
    c.put(1, 14, 'Recipe: 1 cup dough, 4 star cutters, sprinkles', 'dim')
    bar = int(20 * local / LOOP)
    left = max(0, (LOOP - local) // 8)
    c.put(1, 15, 'Oven [', 'dim')
    c.put(7, 15, '█' * bar, 'oven')
    c.put(7 + bar, 15, '░' * (20 - bar), 'dim')
    c.put(27, 15, f'] {left:>2}s', 'dim')
    if hint:
        c.put(1, 17, 'Ctrl+C to stop', 'dim')


def scene(t=0, hint=True):
    local = t % LOOP
    c = Canvas()
    c.put(1, 0, "✦ BADGER'S STAR BAKERY ✦", 'gold')
    c.put(1, 1, '─' * 58, 'dim')
    draw_bubble(c, local)
    draw_badger(c, t)
    draw_oven(c, t)
    draw_steam(c, t)
    draw_twinkles(c, t)
    draw_tray(c, local)
    draw_footer(c, local, hint)
    return c


def animate(out, frames=None, sleep=time.sleep):
    out.write(HIDE)
    t = 0
    try:
        while frames is None or t < frames:
            lines = scene(t).lines()
            out.write(HOME + (CLEAR_EOL + '\n').join(lines) + CLEAR_EOL)
            out.flush()
            sleep(DELAY)
            t += 1
    finally:
        out.write(RESET + SHOW + '\n')
        out.flush()


def main(argv=None, out=None, sleep=time.sleep):
    parser = argparse.ArgumentParser(description='A badger bakes star cookies.')
    parser.add_argument('--once', action='store_true', help='print one picture and stop')
    args = parser.parse_args(argv)
    if out is None:
        out = sys.stdout
    if args.once:
        out.write('\n'.join(scene(ONCE_FRAME, hint=False).lines()) + RESET + '\n')
        out.flush()
        return 0
    try:
        animate(out, sleep=sleep)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
