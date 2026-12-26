"""A tiny, animated bakery window for a terminal."""

import argparse
import sys
import time

RESET = "\x1b[0m"
COLORS = {
    "cream": "\x1b[38;5;230m",
    "gold": "\x1b[38;5;222m",
    "brown": "\x1b[38;5;173m",
    "pink": "\x1b[38;5;217m",
    "blue": "\x1b[38;5;117m",
    "green": "\x1b[38;5;151m",
}


def paint(text, color):
    return COLORS[color] + text + RESET


def picture(frame=0):
    """Return one complete picture; frames alternate the cookies' poses."""
    sway = frame % 2
    stars = ("  *       .                   *       .  " if sway == 0
             else "  .       *                   .       *  ")
    arms = ("    \\ ( o.o ) /       \\ ( ^.^ ) /    " if sway == 0
            else "      ( o.o )           ( ^.^ )      ")
    feet = ("       /   \\             /   \\       " if sway == 0
            else "     _/     \\_         _/     \\_     ")
    middle = ("      (  :  )           (  :  )      " if sway == 0
              else "    / (  :  ) \\       / (  :  ) \\    ")
    def window_row(content, color):
        return paint("       |", "green") + paint(content.ljust(42), color) + paint("|", "green")

    lines = [
        paint("       .------------------------------------------.", "green"),
        window_row("         THE COOKIE WINDOW", "cream"),
        window_row("       fresh from the happy oven", "pink"),
        paint("       |------------------------------------------|", "green"),
        window_row(stars, "blue"),
        window_row("          .-----.       .-----.", "gold"),
        window_row(arms, "gold"),
        window_row(middle, "brown"),
        window_row(feet, "gold"),
        window_row("", "cream"),
        window_row("     ~  a little batch of joy  ~", "pink"),
        paint("       |__________________________________________|", "green"),
        paint("          /____________________________________\\", "brown"),
        paint("             *    warm wishes to you!    *", "cream"),
    ]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one still picture")
    args = parser.parse_args(argv)
    if args.once:
        print(picture())
        return

    try:
        sys.stdout.write("\x1b[?25l\x1b[2J")
        frame = 0
        while True:
            sys.stdout.write("\x1b[H" + picture(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(0.45)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\x1b[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
