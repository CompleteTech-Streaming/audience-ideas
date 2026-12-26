"""A little parade for a terminal, no dependencies required."""
import argparse
import sys
import time

WIDTH, HEIGHT = 60, 18
RESET = '\x1b[0m'
COLORS = {'snow': '97', 'sky': '94', 'gold': '93', 'red': '91',
          'green': '92', 'face': '38;5;223', 'dark': '90', 'white': '97'}


def frame(tick=0):
    canvas = [[(' ', '') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def draw(x, y, text, color):
        if 0 <= y < HEIGHT:
            for i, ch in enumerate(text):
                if 0 <= x + i < WIDTH:
                    canvas[y][x + i] = (ch, color)

    draw(17, 0, '*  THE NUTCRACKER PARADE  *', 'gold')
    for x, y in [(2, 1), (10, 3), (32, 2), (48, 1), (57, 3), (22, 3)]:
        draw(x, y, '✦' if (tick + x) % 3 else '·', 'sky')
    for n in range(-1, 5):
        x = n * 14 + 5 - (tick % 14)
        coat = 'red' if n % 2 == 0 else 'green'
        draw(x + 2, 4, '♛', 'gold')
        draw(x, 5, '┌─★─┐', 'dark')
        draw(x, 6, '│▓▓▓│', 'dark')
        draw(x, 7, '└───┘', 'gold')
        draw(x, 8, '│•ᴗ•│', 'face')
        draw(x, 9, '╰─┬─╯', 'white')
        draw(x - 1, 10, '╱┏━╋━┓╲', coat)
        draw(x - 1, 11, '│┃✦│✦┃│', coat)
        draw(x, 12, '┗━┿━┛', 'gold')
        draw(x, 13, '│   │', 'white')
        if (tick // 2 + n) % 2:
            draw(x, 14, '╱   ╲', 'white')
            draw(x - 1, 15, '▰     ▰', 'dark')
        else:
            draw(x, 14, '│   │', 'white')
            draw(x, 15, '▰   ▰', 'dark')
    draw(0, 16, '─' * WIDTH, 'snow')
    draw(2, 17, '♪  left, right, left ...', 'gold')
    draw(43, 17, 'happy holidays!', 'green')

    lines = []
    for row in canvas:
        out, current = '', ''
        for char, color in row:
            if color != current:
                out += ('\x1b[' + COLORS[color] + 'm') if color else RESET
                current = color
            out += char
        lines.append(out.rstrip() + RESET + '\x1b[K')
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one parade picture')
    args = parser.parse_args()
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write('\x1b[?25l\x1b[2J')
        tick = 0
        while True:
            sys.stdout.write('\x1b[H' + frame(tick))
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
