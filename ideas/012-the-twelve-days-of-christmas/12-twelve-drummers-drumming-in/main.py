#!/usr/bin/env python3
"""A little synchronized holiday drum corps for the terminal."""
import argparse
import sys
import time

RESET = "\033[0m"
GOLD = "\033[1;33m"
RED = "\033[1;31m"
CYAN = "\033[1;36m"
GREEN = "\033[32m"
WHITE = "\033[1;37m"


def paint(text, colour):
    return colour + text + RESET


def frame(beat=0):
    """Return a complete, 60-column-friendly frame for a given beat."""
    raised = beat % 2 == 0
    hats = "   " + "   ".join(["_||_"] * 6)
    faces = "   " + "   ".join(["(oo)"] * 6)
    sticks = "   " + "   ".join(["\\||/" if raised else "/||\\"] * 6)
    drums = "   " + "   ".join(["[<>]"] * 6)
    feet = "   " + "   ".join(["/  >" if raised else "<  \\"] * 6)
    lines = [
        paint("  *       THE TWELVE DAYS OF CHRISTMAS       *", GOLD),
        paint("          TWELVE DRUMMERS DRUMMING", WHITE),
        paint("  .  *  .  *  .  *  .  *  .  *  .  *  .  *", GREEN),
    ]
    for _ in range(2):
        lines.extend([paint(hats, RED), paint(faces, WHITE),
                      paint(sticks, GOLD), paint(drums, CYAN),
                      paint(feet, WHITE)])
    lines.extend([
        paint("  ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~", GREEN),
        paint("       LEFT  RIGHT  LEFT  RIGHT  •  ALL IN STEP!", GOLD),
    ])
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one still picture")
    args = parser.parse_args(argv)
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write("\033[?25l\033[2J")
        beat = 0
        while True:
            sys.stdout.write("\033[H" + frame(beat) + "\033[J")
            sys.stdout.flush()
            time.sleep(0.4)
            beat += 1
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
