"""A little cross-country journey through the winter woods."""
import argparse
import sys
import time

RESET = "\033[0m"
SKY = "\033[38;5;153m"
SNOW = "\033[38;5;255m"
TREE = "\033[38;5;29m"
FOX = "\033[38;5;208m"
DIM = "\033[38;5;111m"


def frame(step=0):
    """Return one complete, coloured frame; every line fits 60 columns."""
    flakes = ["     *                 .                   *", 
              "           .                    *                ."]
    stride = step % 2
    lines = [
        (SKY,  "             THE WINTER GAMES"),
        (DIM,  "                cross-country"),
        (SKY,  flakes[stride]),
        (SKY,  "   .              .              .                ."),
        (TREE, "       /\\                                    /\\"),
        (TREE, "      /  \\          /\\                    /  \\"),
        (TREE, "     / /\\ \\        /  \\                  / /\\ \\"),
        (TREE, "       ||          / /\\ \\                   ||"),
        (TREE, "       ||            ||                      ||"),
        (FOX,  "                       /\\   /\\"),
        (FOX,  "              __      /  \\_/  \\       /"),
        (FOX,  "        /\\___/  \\___(  o   o  )     /"),
        (FOX,  "       /  ~~~~~~~~     \\   ^   /     /"),
        (FOX,  "       \\______________/\\_w_/\\____/" if stride == 0 else "       \\______________/\\_w_/ \\__/"),
        (SNOW, "               /   /     /  /     /" if stride == 0 else "              /   /       /  /   /"),
        (SNOW, "      ________/___/______/__/___/________"),
        (DIM,  "   ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~"),
        (SKY,  "          glide on, little fox!       *"),
    ]
    return "\n".join(colour + text + RESET for colour, text in lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one still picture")
    args = parser.parse_args()
    if args.once:
        print(frame())
        return
    try:
        sys.stdout.write("\033[?25l")
        step = 0
        while True:
            sys.stdout.write("\033[H" + frame(step) + "\n")
            sys.stdout.flush()
            time.sleep(0.4)
            step += 1
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
