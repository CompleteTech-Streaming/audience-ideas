#!/usr/bin/env python3
"""A small reindeer constellation, drawn one star at a time."""
import argparse
import sys
import time

RESET = "\033[0m"
GOLD = "\033[93m"
BLUE = "\033[94m"
DIM = "\033[2;37m"
RED = "\033[91m"
CLEAR = "\033[2J\033[H"
HIDE = "\033[?25l"
SHOW = "\033[?25h"

# The order follows the outline from antlers to nose, body, and hooves.
ART = [
    "        .      *       .                .",
    "                *     *       *",
    "                 \\   / \\     /",
    "              *---* /   *---*        .",
    "                   *     /",
    "                    \\   *       .",
    "       .             *--*",
    "                    /    \\__*",
    "      *---*--------*      o--@",
    "       \\ /          \\    /",
    "    .   *            *--*          *",
    "         \\          / \\  \\",
    "          *        *   *  *",
    "          |        |   |  |       .",
    "          *        *   *  *",
    "   .      '        '   '  '            .",
]
TITLE = "          T H E  S T A R  R E I N D E E R"
FOOTER = "              a little light for the night"


def render(progress=1.0):
    """Return a bounded frame; progress reveals the constellation left to right."""
    progress = max(0.0, min(1.0, progress))
    width = max(map(len, ART))
    cutoff = int(progress * (width + 8))
    lines = [f"{BLUE}{TITLE}{RESET}"]
    for y, row in enumerate(ART):
        out = []
        for x, ch in enumerate(row):
            # Background stars remain visible while the figure is drawn.
            visible = x <= cutoff or (ch == '.' and (x + y) % 2 == 0)
            if not visible or ch == ' ':
                out.append(' ')
            else:
                color = RED if ch == '@' else GOLD if ch in '*o' else DIM if ch == '.' else BLUE
                out.append(f"{color}{ch}{RESET}")
        lines.append(''.join(out).rstrip())
    lines.append(f"{DIM}{FOOTER}{RESET}")
    return '\n'.join(lines)


def animate():
    """Draw repeatedly until interrupted, restoring the cursor even on error."""
    try:
        sys.stdout.write(HIDE)
        while True:
            for step in range(51):
                sys.stdout.write(CLEAR + render(step / 50))
                sys.stdout.flush()
                time.sleep(0.08)
            time.sleep(2)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW + '\n')
        sys.stdout.flush()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print the finished constellation')
    args = parser.parse_args()
    if args.once:
        print(render())
    else:
        animate()


if __name__ == '__main__':
    main()
