"""A very small Christmas tree and a very determined cat."""
import argparse
import sys
import time

WIDTH, HEIGHT = 58, 18
RESET = "\x1b[0m"
COLORS = {
    "snow": "\x1b[38;5;255m", "tree": "\x1b[38;5;71m",
    "trunk": "\x1b[38;5;137m", "gold": "\x1b[38;5;221m",
    "red": "\x1b[38;5;203m", "blue": "\x1b[38;5;81m",
    "pink": "\x1b[38;5;213m", "cat": "\x1b[38;5;223m",
    "dim": "\x1b[38;5;109m",
}
# Each ornament drops in turn; coordinates stay inside the tree until its turn.
BAUBLES = [(27, 5, "red"), (23, 8, "gold"), (31, 9, "blue"),
           (19, 11, "pink"), (34, 12, "red")]
FRAMES_PER_DROP = 5


def picture(frame):
    """Return a coloured, fixed-size scene for a nonnegative animation frame."""
    frame = max(0, frame)
    cells = [[(" ", "snow") for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for offset, char in enumerate(text):
                if 0 <= x + offset < WIDTH:
                    cells[y][x + offset] = (char, color)

    put(2, 0, "*  THE GREAT BAUBLE HEIST  *", "gold")
    put(3, 2, ".  *", "dim")
    put(47, 3, "*  .", "dim")
    put(27, 2, "★", "gold")
    for y in range(3, 14):
        radius = min(11, (y - 2))
        put(27 - radius, y, "/" + "^" * (2 * radius - 1) + "\\", "tree")
    for y, x, garland in [(6, 25, "~*~"), (9, 23, "~*~*~"), (12, 20, "~*~*~*~")]:
        put(x, y, garland, "gold")
    put(26, 14, "|||", "trunk")
    put(26, 15, "|||", "trunk")
    put(1, 16, "─" * 56, "dim")
    put(3, 17, "A little mischief, one bauble at a time.", "dim")

    # The cat reaches towards the tree between drops.
    reaching = frame < len(BAUBLES) * FRAMES_PER_DROP and frame % FRAMES_PER_DROP < 2
    put(42, 10, "/" + chr(92) + "_/" + chr(92), "cat")
    put(42, 11, "( o.o )", "cat")
    put(42, 12, " > ^ <", "cat")
    put(39 if reaching else 42, 13, "___/|" if reaching else " /|", "cat")
    put(42, 14, "(   |)", "cat")
    put(42, 15, "(___)~", "cat")

    for index, (x, y, color) in enumerate(BAUBLES):
        elapsed = frame - index * FRAMES_PER_DROP
        if elapsed < 0:
            put(x, y, "●", color)
        elif elapsed < FRAMES_PER_DROP:
            # Drift away from the tree as the ornament falls.
            fall_y = min(15, y + (elapsed + 1) * 2)
            put(x + min(elapsed + 1, 3), fall_y, "●", color)
        else:
            put(8 + index * 4, 15, "●", color)

    lines = []
    for row in cells:
        line, active = [], None
        for char, color in row:
            if color != active:
                line.append(COLORS[color])
                active = color
            line.append(char)
        lines.append("".join(line).rstrip() + RESET)
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print the finished picture")
    args = parser.parse_args()
    if args.once:
        print(picture(len(BAUBLES) * FRAMES_PER_DROP))
        return
    try:
        sys.stdout.write("\x1b[?25l\x1b[2J")
        frame = 0
        while True:
            sys.stdout.write("\x1b[H" + picture(frame) + "\n")
            sys.stdout.flush()
            time.sleep(0.22)
            frame = (frame + 1) % (len(BAUBLES) * FRAMES_PER_DROP + 12)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\x1b[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
