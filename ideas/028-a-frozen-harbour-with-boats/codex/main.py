"""A little winter harbour, drawn in ANSI colour."""
import argparse
import sys
import time

RESET = "\x1b[0m"
COLORS = {
    "sky": "\x1b[38;5;110m",
    "snow": "\x1b[38;5;195m",
    "ice": "\x1b[38;5;73m",
    "boat": "\x1b[38;5;180m",
    "gold": "\x1b[38;5;221m",
    "pink": "\x1b[38;5;211m",
    "blue": "\x1b[38;5;117m",
    "dim": "\x1b[38;5;60m",
}

# Each row has a base colour; the bulbs and stars are coloured separately.
SCENE = [
    ("sky",  "        *          .       *             .       *"),
    ("sky",  "   .             .              .                 ."),
    ("sky",  "                         _..._       *"),
    ("sky",  "    *                  .'     '.             ."),
    ("sky",  "                       |  .    |"),
    ("sky",  "    .                   '.___.'        *"),
    ("snow", "       /\\             /\\      /\\              /\\"),
    ("snow", "  /\\ /  \\    /\\   /  \\ /\\/  \\    /\\    /  \\"),
    ("dim",  "_/__V____\\__/__\\_/____V________\\__/__\\__/____\\_"),
    ("boat", "             |                         |"),
    ("boat", "          o /|\\ o                  o /|\\ o"),
    ("boat", "         o / | \\ o                o / | \\ o"),
    ("boat", "        o /  |  \\ o              o /  |  \\ o"),
    ("boat", "      __o____|____o__           __o____|____o__"),
    ("boat", "      \\ o o o o o /             \\ o o o o o /"),
    ("ice",  "  _____\\_________/_______________\\_________/_______"),
    ("ice",  "       /  .  \\       __/   .  \\       /  .   \\"),
    ("snow", "  .          F R O Z E N   H A R B O U R          ."),
]


def render(frame=0):
    """Return one picture; frame changes the colours of the lights."""
    rows = []
    bulb = 0
    palette = (COLORS["gold"], COLORS["pink"], COLORS["blue"])
    for base, line in SCENE:
        out = [COLORS[base]]
        for char in line:
            if char == "o":
                out.extend((palette[(bulb + frame) % len(palette)], char, COLORS[base]))
                bulb += 1
            elif char == "*":
                out.extend((COLORS["gold"] if frame % 2 == 0 else COLORS["snow"], char, COLORS[base]))
            else:
                out.append(char)
        out.append(RESET)
        rows.append("".join(out))
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one still picture")
    args = parser.parse_args()
    if args.once:
        print(render())
        return
    try:
        sys.stdout.write("\x1b[?25l\x1b[2J")
        frame = 0
        while True:
            sys.stdout.write("\x1b[H" + render(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\x1b[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
