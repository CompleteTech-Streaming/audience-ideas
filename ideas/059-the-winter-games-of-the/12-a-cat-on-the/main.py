"""A tiny winter-games luge run for a terminal."""
import argparse
import sys
import time

RESET = "\033[0m"
SKY = "\033[38;5;117m"
SNOW = "\033[38;5;231m"
GOLD = "\033[38;5;220m"
CAT = "\033[38;5;223m"
ICE = "\033[38;5;81m"
DIM = "\033[38;5;110m"


def picture(frame=0, finished=False):
    """Return one coloured frame, with no terminal-control cursor movements."""
    position = 34 if finished else (frame % 28) + 3
    padding = " " * position
    sparkle = "✦" if frame % 2 == 0 else "·"
    caption = "FINISH!  Purrfect run!" if finished else "THE CAT ON THE LUGE"
    lines = [
        f"{GOLD}  ✦  THE WINTER GAMES OF THE ANIMALS  ✦{RESET}",
        f"{SKY}       {sparkle}              ·              {sparkle}       *{RESET}",
        f"{DIM}    /\\          /\\               /\\          /\\{RESET}",
        f"{DIM}   /  \\   /\\  /  \\     /\\      /  \\   /\\  /  \\{RESET}",
        f"{SNOW}  / ❄  \\/  \\/ ❄  \\___/  \\____/ ❄  \\/  \\/ ❄  \\{RESET}",
        f"{SKY}                    {caption}{RESET}",
        "",
        f"{CAT}{padding} /\\_/\\{RESET}",
        f"{CAT}{padding}( =^.^=)  {GOLD}✦{RESET}",
        f"{CAT}{padding} / >♥< \\{RESET}",
        f"{GOLD}{padding}╰───────╯  {"⚑" if finished else "·"}{RESET}",
        f"{ICE}  ═════════════════════════════════════════════════════{RESET}",
        f"{ICE}    ╲  _  _  _  _  _  _  _  _  _  _  _  _  _  _  ╱{RESET}",
        f"{SNOW}     ╲______________________________________________╱{RESET}",
        f"{SKY}       ❄     ❄       ❄       ❄       ❄      ❄{RESET}",
        f"{GOLD}  {'★  A GOLD-MEDAL GLIDE!  ★' if finished else '  WHEEEE!  ·  SLIDING TO THE FINISH'}{RESET}",
    ]
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print the finished picture")
    args = parser.parse_args(argv)
    if args.once:
        print(picture(finished=True))
        return
    try:
        sys.stdout.write("\033[?25l\033[2J")
        frame = 0
        while True:
            sys.stdout.write("\033[H" + picture(frame) + "\033[J")
            sys.stdout.flush()
            time.sleep(0.12)
            frame += 1
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
