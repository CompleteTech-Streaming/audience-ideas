"""A little polar bear paints the aurora in your terminal."""
import argparse
import itertools
import sys
import time

RESET = "\x1b[0m"
COLORS = {"sky": "\x1b[38;5;153m", "green": "\x1b[38;5;121m",
          "blue": "\x1b[38;5;117m", "purple": "\x1b[38;5;183m",
          "bear": "\x1b[38;5;231m", "brush": "\x1b[38;5;215m",
          "snow": "\x1b[38;5;195m"}

# Each line is a sequence of independently coloured pieces.
SCENE = [
    [("sky", "       *       .                         *")],
    [("green", "          ~~~    ~~~~~     ~~~~~~"), ("sky", "      .")],
    [("green", "      ~~     ~~~~     ~~~~~"), ("blue", "  ~~~~~~~~")],
    [("blue", "    ~~   ~~~~~   ~~~~~~"), ("purple", "     ~~~~~~~")],
    [("purple", "       ~~      ~~    ~~~~~~~~"), ("sky", "     *")],
    [("sky", "  .                                    .")],
    [("bear", "                        __"), ("green", "     ~"), ("brush", "/////")],
    [("bear", "              .--.     /  \\"), ("brush", "   /////")],
    [("bear", "             /  o \\  /    \\"), ("brush", " ////")],
    [("bear", "        _.-(   ^  _)/      \\"), ("brush", "//")],
    [("bear", "      .'    `--' /  \u005c       "), ("brush", "/")],
    [("bear", "     /          /    \u005c     "), ("brush", "/")],
    [("bear", "    |   .------'      \u005c   "), ("brush", "/")],
    [("bear", "    |  /   |   |       \u005c "), ("brush", "/")],
    [("bear", "    (__)  (____)        "), ("brush", "|")],
    [("snow", "  _/_____________________________________________\\_")],
    [("snow", "      *       PAINTING THE NORTHERN LIGHTS       *")],
]


def render(frame=0):
    """Return a complete coloured frame, with the aurora gently shifting."""
    aurora = ("green", "blue", "purple")
    lines = []
    for line in SCENE:
        pieces = []
        for color, text in line:
            if color in aurora:
                color = aurora[(aurora.index(color) + frame) % len(aurora)]
            pieces.append(COLORS[color] + text + RESET)
        lines.append("".join(pieces))
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one finished picture")
    args = parser.parse_args()
    if args.once:
        print(render())
        return
    try:
        sys.stdout.write("\x1b[?25l\x1b[2J")
        for frame in itertools.count():
            sys.stdout.write("\x1b[H" + render(frame) + "\n")
            sys.stdout.flush()
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\x1b[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
