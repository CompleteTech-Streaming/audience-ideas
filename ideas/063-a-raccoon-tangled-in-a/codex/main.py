"""A tiny raccoon caught up in holiday lights."""
import argparse
import itertools
import sys
import time

RESET = "\x1b[0m"
COLORS = ("\x1b[91m", "\x1b[93m", "\x1b[96m", "\x1b[95m", "\x1b[92m")
DIM = "\x1b[90m"
WHITE = "\x1b[97m"
CYAN = "\x1b[36m"

# Each @ is a bulb on one continuous, very tangled cord.
ART = (
    "                 *       .        *",
    "         .            tangled & bright",
    "                         .",
    "              /\\___/\\",
    "             /  ◕ ◕  \\       .",
    "            (  = ^ =  )",
    "        @----\\  v  /----@",
    "       /      )~~~(       \\",
    "      @    .-' @---@ '-.   @",
    "       \\  /  /       \\  \\ /",
    "        @|  |  @---@  |  @",
    "         \\  \\ /     \\ /  /     /\\",
    "          '-@\\_______/@-'  __/  \\",
    "              / / \\ \\    /  =  /",
    "             (_/   \\_)  /==/ /_/",
    "        .  *     snow much mischief!    *  .",
    "     ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~",
)


def render_frame(frame=0):
    """Return a complete colored picture; frame shifts the bulb colors."""
    lines = []
    bulb = 0
    for row, line in enumerate(ART):
        pieces = []
        for char in line:
            if char == "@":
                pieces.append(COLORS[(bulb + frame) % len(COLORS)] + "●" + RESET)
                bulb += 1
            elif char in "*." and (row < 3 or row >= 15):
                pieces.append(CYAN + char + RESET)
            elif row in (1, 15):
                pieces.append(DIM + char + RESET)
            else:
                pieces.append(WHITE + char + RESET)
        lines.append("".join(pieces))
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one still picture")
    args = parser.parse_args(argv)
    if args.once:
        print(render_frame())
        return
    try:
        sys.stdout.write("\x1b[?25l\x1b[2J")
        for frame in itertools.count():
            sys.stdout.write("\x1b[H" + render_frame(frame) + RESET)
            sys.stdout.flush()
            time.sleep(0.4)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\x1b[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
