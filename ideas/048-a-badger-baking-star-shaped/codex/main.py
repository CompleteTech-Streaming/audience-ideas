#!/usr/bin/env python3
"""A tiny, colourful badger bakery for the terminal."""

import argparse
import itertools
import sys
import time

RESET = "\033[0m"
CREAM = "\033[38;5;230m"
BROWN = "\033[38;5;173m"
GOLD = "\033[38;5;221m"
PINK = "\033[38;5;217m"


def paint(text, colour):
    return colour + text + RESET


def picture(frame=0):
    """Return a complete 18-row scene; frame changes the oven sparkle."""
    sparkle = ("✦", "·", "✧", "·")[frame % 4]
    interior = [
        "  fresh from the oven                 *  *  *",
        "",
        "       /\\_/\\          .-------------------.",
        "      / ▰   ▰ \\         |  " + sparkle + "  WARM & COSY   |",
        "     |  / ^ \\ |        |   _____________   |",
        "     |  \\_ᴥ_/ |        |  |  ★   ★   ★  |  |",
        "      \\_____/         |  |   ★   ★    |  |",
        "     /|  ♥  |\\        |  |_____________|  |",
        "    / |_____| \\       |       ( • )       |",
        "   /  /     \\  \\      '-------------------'",
        "  /__/       \\__\\        ★    ★    ★",
        "  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        "       a little love in every star cookie",
    ]
    lines = [paint("             THE LITTLE STAR BAKERY", GOLD),
             paint("  ✦    ·    ✧                              ·    ✦", GOLD),
             paint("  ┌" + "─" * 50 + "┐", BROWN)]
    for row in interior:
        # Pad before adding escapes, so the frame always stays aligned.
        colour = lambda char: GOLD if char in "★✦✧*" else PINK if char == "♥" else CREAM
        decorated = "".join(paint("".join(group), shade)
                            for shade, group in itertools.groupby(row.ljust(50), colour))
        lines.append(paint("  │", BROWN) + decorated + paint("│", BROWN))
    lines.extend([paint("  └" + "─" * 50 + "┘", BROWN),
                  paint("                ✦  baked with joy  ✦", GOLD)])
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Watch a badger bake star cookies.")
    parser.add_argument("--once", action="store_true", help="print one finished picture")
    args = parser.parse_args(argv)
    if args.once:
        print(picture())
        return

    # Hide and restore the cursor only on an interactive terminal.
    interactive = sys.stdout.isatty()
    try:
        if interactive:
            sys.stdout.write("\033[?25l")
        for frame in itertools.count():
            if interactive:
                sys.stdout.write("\033[H\033[2J")
            sys.stdout.write(picture(frame) + "\n")
            sys.stdout.flush()
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        if interactive:
            sys.stdout.write(RESET + "\033[?25h\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
