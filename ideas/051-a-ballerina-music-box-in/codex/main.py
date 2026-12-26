"""A little music box on a snowy winter windowsill."""
import argparse
import sys
import time

WIDTH, HEIGHT = 58, 18
RESET = "\033[0m"
COLORS = {
    "sky": "\033[38;5;110m", "snow": "\033[38;5;231m",
    "frame": "\033[38;5;180m", "gold": "\033[38;5;221m",
    "pink": "\033[38;5;217m", "wood": "\033[38;5;173m",
    "dim": "\033[38;5;67m",
}


def picture(frame=0):
    """Return one complete, colored frame, with no cursor controls."""
    canvas = [[(' ', 'sky') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        for i, char in enumerate(text):
            if 0 <= x + i < WIDTH and 0 <= y < HEIGHT:
                canvas[y][x + i] = (char, color)

    # A window divided by a central mullion, looking out onto a winter night.
    put(3, 0, '╭' + '─' * 50 + '╮', 'frame')
    for y in range(1, 13):
        put(3, y, '│', 'frame')
        put(54, y, '│', 'frame')
        put(29, y, '│', 'frame')
    put(3, 13, '╰' + '─' * 50 + '╯', 'frame')
    put(6, 2, '☾', 'gold')
    put(37, 2, '✦', 'gold')
    put(8, 10, '✧', 'dim')
    # Snow drifts behind the music box; deterministic positions keep each frame tidy.
    for x, y, speed in [(12, 1, 1), (22, 3, 2), (46, 1, 1),
                         (50, 5, 2), (8, 6, 1), (35, 4, 1),
                         (17, 8, 2), (41, 8, 1), (25, 2, 1)]:
        put(x, 1 + (y + frame * speed) % 11, '·' if x % 2 else '❄', 'snow')
    put(4, 11, '  ❄      .         ❄', 'snow')
    put(31, 11, '  .       ❄       .', 'snow')
    put(4, 12, '▁▂▃▂▁▂▃▂▁▂▁▂▃▂▁▂▁▂▁▂▃▂▁▂▁▂▁▂▃▂▁▂▁▂▁▂▃▂▁▂▁▂▁▂▁▂▁▂▁', 'snow')
    # The dancer turns between two poses above her velvet-lined box.
    put(28, 3, '●', 'pink')
    poses = [('╲│╱', '╱◦◦╲', ' ╱ '), ('─┼─', '╱✧✧╲', ' ╲ ')]
    arms, skirt, legs = poses[(frame // 3) % len(poses)]
    put(27, 4, arms, 'pink')
    put(27, 5, ' │ ', 'pink')
    put(26, 6, skirt, 'pink')
    put(27, 7, legs, 'pink')
    put(28, 8, '│', 'gold')
    put(18, 9, '╭───────✦───────╮', 'gold')
    put(18, 10, '│  ♫  MUSIC  ♫  │', 'wood')
    put(18, 11, '╰───────────────╯', 'gold')
    put(17, 12, '╰─●───────────●─╯', 'wood')
    put(1, 14, '╔' + '═' * 54 + '╗', 'frame')
    put(1, 15, '║' + ' ' * 54 + '║', 'frame')
    put(1, 16, '╚' + '═' * 54 + '╝', 'frame')
    put(19, 15, 'a winter lullaby', 'gold')
    put(16, 17, '✧  let it snow  ✧', 'dim')

    lines = []
    for row in canvas:
        line, current = '', None
        for char, color in row:
            if color != current:
                line += COLORS[color]
                current = color
            line += char
        lines.append(line.rstrip() + RESET)
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write('\033[?25l')
        frame = 0
        while True:
            sys.stdout.write('\033[H\033[2J' + picture(frame) + '\n')
            sys.stdout.flush()
            frame += 1
            time.sleep(0.3)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
