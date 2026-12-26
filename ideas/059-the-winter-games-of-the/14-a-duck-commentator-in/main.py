"""A tiny, animated broadcast from the animal winter games."""
import argparse
import itertools
import re
import sys
import time

RESET = "\033[0m"
CYAN = "\033[96m"
YELLOW = "\033[93m"
WHITE = "\033[97m"
RED = "\033[91m"
DIM = "\033[90m"

BULLETINS = (
    "The penguins are gliding into the lead!",
    "A snow hare sticks the landing!",
    "What a splendid day for the games!",
    "The crowd goes wild for the otters!",
)


def paint(text, colour):
    return colour + text + RESET


def frame(tick=0):
    """Return a complete, fixed-size scene, including its colours."""
    snow = ("  *     .       *    . ", "    .      *      .   *")[tick % 2]
    lamp = paint("ON AIR", RED if tick % 2 == 0 else WHITE)
    headline = BULLETINS[(tick // 3) % len(BULLETINS)]
    lines = [
        paint("  ╭────────── WINTER GAMES RADIO ─────────────────────╮", CYAN),
        "  │  " + lamp + "  •  LIVE FROM THE SNOW                  │",
        "  │                                                  │",
        "  │       " + paint("__", YELLOW) + "              ┌───────────────────────┐  │",
        "  │   ___" + paint("(o )", YELLOW) + "             │" + paint(snow, CYAN) + "│  │",
        "  │  /   " + paint("( >", YELLOW) + "   ♪         │  /\\    /\\      /\\   │  │",
        "  │  \\  " + paint("(  )", YELLOW) + "             │ /  \\__/  \\____/  \\  │  │",
        "  │   `───┘   " + paint("◉", RED) + "           │       WINTER GAMES    │  │",
        "  │     │    ╱             └───────────────────────┘  │",
        "  │  ───┴───╱──────────────────────────────────────  │",
        "  │       " + paint("MIC", DIM) + "      DUCK COMMENTARY  /  BOOTH 01       │",
        "  │                                                  │",
        "  │  " + paint("❝", YELLOW) + " " + headline.ljust(42) + paint("❞", YELLOW) + "  │",
        "  │                                                  │",
        paint("  ╰──────────────────────────────────────────────────╯", CYAN),
        paint("     ~ broadcasting cheer across the snowy games ~", DIM),
    ]
    # Keep the booth's right wall straight even when coloured details change.
    for index in range(1, 14):
        line = lines[index]
        body = line[3:line.rfind("│")].rstrip()
        visible_width = len(re.sub(r"\x1b\[[0-9;]*m", "", body))
        lines[index] = "  │" + body + " " * (50 - visible_width) + "│"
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
        for tick in itertools.count():
            sys.stdout.write("\033[H" + frame(tick) + "\n")
            sys.stdout.flush()
            time.sleep(0.7)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
