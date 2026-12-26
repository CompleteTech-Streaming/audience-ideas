#!/usr/bin/env python3
"""A little winter night, animated entirely with terminal text."""
import argparse
import sys
import time

RESET = "\033[0m"
COLORS = {"sky": "\033[38;5;153m", "aurora": "\033[38;5;121m",
          "violet": "\033[38;5;183m", "snow": "\033[38;5;255m",
          "hat": "\033[38;5;203m", "owl": "\033[38;5;180m",
          "gold": "\033[38;5;221m"}


def paint(text, color):
    return COLORS[color] + text + RESET


def frame(tick=0):
    """Return a complete 18-line, at-most-60-column picture."""
    waves = [
        ("    ~~~     ~~~~~      ~~~~     ~~~~~", "       ~~~~~     ~~~~~~     ~~~~~"),
        ("      ~~~~     ~~~~~      ~~~~~     ~~~", "    ~~~~~     ~~~~~~     ~~~~~"),
        ("   ~~~~~     ~~~~~~     ~~~~      ~~~", "      ~~~~~     ~~~~~     ~~~~~~"),
    ]
    top, bottom = waves[tick % len(waves)]
    eyes = ("(  o   o  )", "(  -   -  )")[tick % 12 == 6]
    note = ("Hoo...", "  Hoo!", "Hoo-hoo!")[tick % 3]
    lines = [
        paint("  *       .          *          .        *       .", "sky"),
        paint(top, "aurora"),
        paint(bottom, "violet"),
        paint("  .       *        .       *         .       *", "sky"),
        paint("                         *", "snow"),
        paint("                        /\\", "hat"),
        paint("                       /  \\__", "hat") + paint("o", "snow"),
        paint("                      /_______\\", "hat"),
        paint("                     ", "owl") + paint("[=========]", "snow"),
        paint("                     /" + eyes + "\\", "owl") + paint("    " + note, "gold"),
        paint("       /\\           ", "aurora") + paint("/  \\  ^  /  \\", "owl"),
        paint("      /__\\          ", "aurora") + paint("\\   '---'   /", "owl"),
        paint("      /  \\           ", "aurora") + paint("\\  ~~~~~  /", "owl"),
        paint("     /____\\           ", "aurora") + paint("'-------'", "owl"),
        paint("       ||               ^^ ^^", "gold"),
        paint("             ___________||_||___________", "owl"),
        paint("      *    _/                            \\_       *", "snow"),
        paint("  ________/________________________________\\________", "snow"),
    ]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description="An owl hoots beneath the northern lights.")
    parser.add_argument("--once", action="store_true", help="print one still picture")
    args = parser.parse_args(argv)
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write("\033[?25l\033[2J")
        tick = 0
        while True:
            sys.stdout.write("\033[H" + frame(tick))
            sys.stdout.flush()
            tick += 1
            time.sleep(0.45)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
