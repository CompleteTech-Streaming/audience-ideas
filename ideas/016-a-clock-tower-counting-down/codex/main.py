"""A little snowy clock tower, counting down to local midnight."""
import argparse
import datetime as dt
import random
import sys
import time

RESET = "\033[0m"
BLUE = "\033[38;5;110m"
WHITE = "\033[38;5;195m"
GOLD = "\033[38;5;222m"
DIM = "\033[38;5;67m"
WIDTH = 60


def time_left(now):
    """Return whole seconds until the next local midnight."""
    midnight = dt.datetime.combine(now.date() + dt.timedelta(days=1), dt.time())
    return max(0, int((midnight - now).total_seconds() + 0.999999))


def countdown(seconds):
    hours, rest = divmod(seconds, 3600)
    minutes, seconds = divmod(rest, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}"


def picture(now, frame=0):
    """Build exactly 18 lines, with falling snow kept clear of the tower."""
    left = countdown(time_left(now))
    lines = [
        "                  *  MIDNIGHT WATCH  *",
        "                         .       .",
        "                         /\\",
        "                        /  \\",
        "                       /____\\",
        "                       |    |",
        "                      /| /\\ |\\",
        "                     /_|/  \\|_\\",
        "                     |  .--.  |",
        "                     | / 12 \\ |",
        f"                     | |{now:%H:%M}| |",
        "                     | \\ 6  / |",
        "                     |  '--'  |",
        "          /\\         |  [##]  |         /\\",
        "         /  \\        |  [##]  |        /  \\ ",
        "       _/____\\______|________|______/____\\_",
        f"              ~~~  {left} until midnight  ~~~",
        "  *  .  *   .  *  .  *   .  *  .  *   .  *  .  *  .  *",
    ]
    rng = random.Random(frame // 2)
    result = []
    for row, line in enumerate(lines):
        chars = list(line.ljust(WIDTH))
        if 1 <= row <= 15:
            for col in list(range(2, 18)) + list(range(42, 58)):
                if chars[col] == ' ' and rng.random() < 0.055:
                    chars[col] = rng.choice(('.', '*', '+'))
        color = GOLD if row in (0, 8, 9, 10, 11, 12, 16) else WHITE if row == 17 else BLUE
        result.append(color + ''.join(chars).rstrip() + RESET)
    return '\n'.join(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one still picture')
    args = parser.parse_args()
    if args.once:
        print(picture(dt.datetime.now()))
        return
    try:
        sys.stdout.write('\033[?25l\033[2J')
        frame = 0
        while True:
            sys.stdout.write('\033[H' + picture(dt.datetime.now(), frame) + '\033[J')
            sys.stdout.flush()
            frame += 1
            time.sleep(0.25)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + '\033[?25h\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
