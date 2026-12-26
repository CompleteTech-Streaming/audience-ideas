"""A tiny, colourful corner of the toy workshop."""
import argparse
import itertools
import sys
import time

RESET = "\033[0m"
COLORS = (("CHERRY RED", 91), ("MINT GREEN", 92), ("SKY BLUE", 94), ("GOLDEN YELLOW", 93))


def color(text, code):
    return f"\033[{code}m{text}{RESET}"


def frame(step=0):
    """Return a complete picture; each four frames changes paint."""
    name, paint = COLORS[(step // 4) % len(COLORS)]
    sparks = ("  .  *  .", " *  .  * ", "  *  .  *", " .  *  . ")[step % 4]
    lines = [
        color("╭──────────────────────────────────────────────────────╮", 36),
        color("│", 36) + color("       SANTA'S  •  TOY PAINT STATION                  ", 93) + color("│", 36),
        color("├──────────────────────────────────────────────────────┤", 36),
        "│     ✦              PAINT-O-MATIC             ✦       │",
        "│                ┌─────────────────┐                   │",
        "│                │  " + color(f"{name:^13}", paint) + "  │                   │",
        "│                └────────┬────────┘                   │",
        "│                         ▼                            │",
        "│                     " + color(sparks, paint) + "                        │",
        "│                   " + color("     ______", paint) + "       [ paint ]         │",
        "│                   " + color(" ___/|_||_\\`.__", paint) + "                    │",
        "│                   " + color("(   _    _    _\\", paint) + "                   │",
        "│                   " + color("=`-(_)--(_)--'", paint) + "                     │",
        "│        ══════════════════════════════════════        │",
        "│           o      o      o      o      o              │",
        "│     " + color("A fresh coat for a merry little ride!", 92) + "            │",
        color("╰──────────────────────────────────────────────────────╯", 36),
    ]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one finished picture")
    args = parser.parse_args()
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write("\033[?25l\033[2J")
        for step in itertools.count():
            sys.stdout.write("\033[H" + frame(step) + "\n")
            sys.stdout.flush()
            time.sleep(0.25)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
