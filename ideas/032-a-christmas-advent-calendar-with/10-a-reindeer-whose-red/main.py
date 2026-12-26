#!/usr/bin/env python3
"""A little reindeer waits in the winter fog."""
import argparse
import itertools
import sys
import time

RESET = "\x1b[0m"
CLEAR = "\x1b[2J\x1b[H"
HIDE = "\x1b[?25l"
SHOW = "\x1b[?25h"


def paint(text, color):
    return f"\x1b[{color}m{text}{RESET}"


def frame(tick=0):
    """Return a complete 18-line scene, including ANSI colors."""
    fog = ("   ~  .  ~       ~    .       ~    .   ~", 
           "      .   ~    .      ~   .       ~     .")
    glow = paint("●", "1;91" if tick % 2 == 0 else "31")
    rays = paint("✧", "1;93") if tick % 2 == 0 else " "
    rows = [
        paint("  ✦          THE FOGGY FOREST          ✦", "1;96"),
        paint("       .         *           .", "2;37"),
        paint("  ~     .       ~       .       ~      .", "2;37"),
        paint("         \\  /           \\  /", "33"),
        paint("       \\  \\/  /       \\  \\/  /", "33"),
        paint("        \\    /         \\    /", "33"),
        paint("         \\  /___________\\  /", "33"),
        paint("          /  /           \\  \\", "33"),
        paint("         /  |   ◕     ◕   |  \\", "33"),
        paint("  .     (   |      ^      |   )", "33") + paint("   .", "2;37"),
        paint("         \\   \\   \\___/   /   /", "33"),
        paint("          '---\\         /---'", "33"),
        paint("               \\   ", "33") + rays + glow + rays + paint("   /", "33"),
        paint("                '-------'", "33"),
        paint(fog[tick % 2], "2;37"),
        paint(" ~      .       ~       .        ~      .", "2;37"),
        paint("  ❄     A little light in the mist     ❄", "96"),
        paint(" ─────────────────────────────────────────", "2;36"),
    ]
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one still picture")
    args = parser.parse_args()
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write(HIDE + CLEAR)
        for tick in itertools.count():
            sys.stdout.write("\x1b[H" + frame(tick) + "\n")
            sys.stdout.flush()
            time.sleep(0.6)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
