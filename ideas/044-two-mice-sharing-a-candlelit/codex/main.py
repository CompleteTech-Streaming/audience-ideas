"""A tiny candlelit dinner, drawn with ANSI escape sequences."""
import argparse
import itertools
import sys
import time

RESET = "\033[0m"
COLORS = {"sky": 94, "gold": 93, "mouse": 97, "rose": 95,
          "cup": 96, "table": 33, "dim": 90}


def paint(text, color):
    return f"\033[{COLORS[color]}m{text}{RESET}"


def picture(frame=0):
    """Return one complete picture; frame only changes the candlelight."""
    flame = ("  *  ", "  ✦  ", "  •  ")[frame % 3]
    stars = ("    ✧                         ·          ✧",
             "    ·                         ✧          ·")[frame % 2]
    lines = [
        paint(stars, "sky"),
        paint("                 a little dinner for two", "gold"),
        "",
        paint("                         " + flame, "gold"),
        paint("          (\\_/ )          │          ( \\_/)", "mouse"),
        paint("          ( •.• )         ╱│╲         ( •.• )", "mouse"),
        paint("          / >♥< /        ┌─┐        / >♥< /", "rose"),
        paint("       .-'       '-------│ │-------'       '-.", "cup"),
        paint("      /      ◦      .----┴─┴----.      ◦      \\", "cup"),
        paint("     |      ( )     |  ♡   ♡    |     ( )      |", "cup"),
        paint("     |       '      '-----------'      '       |", "cup") + paint("  .--.", "cup"),
        paint("      \\                                       /", "cup") + paint(" /    \\", "cup"),
        paint("       \\                                     /", "cup") + paint(" |    |", "cup"),
        paint("        '._                               _.'", "cup") + paint("  \\__/", "cup"),
        paint("           '-----------------------------'", "cup"),
        paint("          '==============================='", "table"),
        paint("                ✧  made with love  ✧", "gold"),
    ]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one picture and exit")
    args = parser.parse_args(argv)
    if args.once:
        print(picture())
        return
    try:
        sys.stdout.write("\033[?25l")
        for frame in itertools.count():
            sys.stdout.write("\033[H\033[2J" + picture(frame) + "\n")
            sys.stdout.flush()
            time.sleep(0.45)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
