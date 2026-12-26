"""A tiny reindeer workout in Santa's workshop."""
import argparse
import sys
import time

RESET = "\x1b[0m"
RED = "\x1b[91m"
GREEN = "\x1b[92m"
GOLD = "\x1b[93m"
CYAN = "\x1b[96m"
BROWN = "\x1b[33m"


def frame(step=0):
    """Return one complete, coloured, 60-by-18-safe picture."""
    legs = (r"            /  /        \  \ ", r"           /  /          \  \ ")[step % 2]
    belt = ("= = = = = = = = = = =", " = = = = = = = = = = ")[step % 2]
    lines = [
        (GREEN, "  ╔══════════ REINDEER FITNESS CLUB ══════════╗"),
        (GREEN, "  ║     ★  Strong legs for snowy skies!  ★     ║"),
        (GREEN, "  ╚═══════════════════════════════════════════╝"),
        (GOLD,  "       \\  /     \\  /             ┌──────────┐"),
        (GOLD,  "        \\/_______\\/              │ GO, DEER!│"),
        (BROWN, "        /  •   •  \\               └──────────┘"),
        (BROWN, "       (     ^     )    ____"),
        (RED,   "        \\  '---'  /____/    \\      ♫"),
        (BROWN, "         \\_______/           |"),
        (BROWN, "             |                |"),
        (BROWN, legs),
        (CYAN,  "       ┌─────────────────────────┐"),
        (CYAN,  "       │ " + belt + " │   ┌───┐"),
        (CYAN,  "       ╰─◉───────────────────◉───╯───┤ + │"),
        (CYAN,  "          ╱                    ╲     └─┬─┘"),
        (GREEN, "  ❄   ═══╧══════════════════════╧══════╧══   ❄"),
        (GOLD,  "             Every hoof counts!"),
    ]
    return "\n".join(colour + line + RESET for colour, line in lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one still picture")
    args = parser.parse_args(argv)
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write("\x1b[?25l\x1b[2J")
        step = 0
        while True:
            sys.stdout.write("\x1b[H" + frame(step) + "\n")
            sys.stdout.flush()
            step += 1
            time.sleep(0.3)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\x1b[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
