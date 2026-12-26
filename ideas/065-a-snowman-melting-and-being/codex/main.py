"""A little winter story, drawn entirely with terminal colours."""
import argparse
import sys
import time

WIDTH, HEIGHT = 58, 17
RESET = "\033[0m"
COLORS = {"snow": "\033[97m", "sky": "\033[96m", "sun": "\033[93m",
          "red": "\033[91m", "blue": "\033[94m", "ground": "\033[36m",
          "brown": "\033[33m"}


class Canvas:
    def __init__(self):
        self.cells = [[(" ", "snow") for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(self, x, y, text, color="snow"):
        if 0 <= y < HEIGHT:
            for offset, char in enumerate(text):
                if 0 <= x + offset < WIDTH and char != " ":
                    self.cells[y][x + offset] = (char, color)

    def render(self):
        lines = []
        for row in self.cells:
            line, current = "", None
            for char, color in row:
                if color != current:
                    line += COLORS[color]
                    current = color
                line += char
            lines.append(line.rstrip() + RESET)
        return "\n".join(lines)


def frame(step):
    """Return one of eight story beats, looping for any integer step."""
    step %= 8
    c = Canvas()
    c.put(2, 0, "*  THE SNOWMAN & THE SNOW DAY  *", "sky")
    c.put(2, 1, "------------------------------------------------------", "ground")
    c.put(4, 3, "*", "sky")
    c.put(15, 4, ".", "sky")
    c.put(39, 3, "+", "sky")
    c.put(21, 6, "*", "sky")
    c.put(46, 7, ".", "sky")
    c.put(48, 3, "\\ | /", "sun")
    c.put(48, 4, "- O -", "sun")
    c.put(48, 5, "/ | \\", "sun")
    c.put(5, 8, "  /\\", "ground")
    c.put(5, 9, " /  \\", "ground")
    c.put(5, 10, "/____\\", "ground")
    c.put(7, 11, "||", "brown")
    c.put(1, 13, "~ * ~ ~ ~ * ~ ~ ~ ~ * ~ ~ ~ * ~ ~ ~ ~ * ~ ~ ~ ~ * ~", "ground")
    c.put(1, 14, "________________________________________________________", "snow")

    # The children are always ready to help, with bright hats and scarves.
    c.put(14, 8, "_o_", "red")
    c.put(14, 9, "(')>", "snow")
    c.put(13, 10, "--|/", "red")
    c.put(14, 11, "/ \\", "blue")
    c.put(43, 8, "_o_", "blue")
    c.put(42, 9, "<(')", "snow")
    c.put(42, 10, "\\|--", "blue")
    c.put(43, 11, "/ \\", "red")

    if step in (0, 1, 7):
        c.put(28, 4, "_===_", "brown")
        c.put(28, 5, "(o o)")
        c.put(28, 6, "( :> )")
        c.put(26, 7, "--( : )--", "red")
        c.put(27, 8, "(  :  )")
        c.put(26, 9, "(   :   )")
        c.put(26, 10, "(       )")
        c.put(27, 11, "(_______)")
    elif step == 2:
        c.put(29, 6, "_===_", "brown")
        c.put(29, 7, "(o o)")
        c.put(28, 8, "(  :> )")
        c.put(26, 9, "--( :  )--", "red")
        c.put(27, 10, "(   :   )")
        c.put(27, 11, "(_______)")
        c.put(37, 12, ".", "sky")
    elif step == 3:
        c.put(29, 9, "_===_", "brown")
        c.put(28, 10, "( o o )")
        c.put(27, 11, "(  :>  )")
        c.put(25, 12, "~(______)~~", "sky")
    elif step == 4:
        c.put(28, 11, "_===_", "brown")
        c.put(24, 12, "~~  .  :  .  ~~", "sky")
    elif step == 5:
        c.put(27, 10, "(  :  )")
        c.put(26, 11, "(   :   )")
        c.put(27, 12, "(_______)")
        c.put(20, 11, "o", "snow")
        c.put(38, 11, "o", "snow")
    else:
        c.put(28, 7, "(o o)")
        c.put(28, 8, "( :> )")
        c.put(26, 9, "--( : )--", "red")
        c.put(27, 10, "(  :  )")
        c.put(26, 11, "(_______)")
        c.put(39, 7, "_===_", "brown")

    captions = ["A snowy friend, made with love.", "A little sunshine warms the day.",
                "Drip... drip...", "The snowman is getting smaller!",
                "Oh! Just a puddle and a hat.", "Let's roll some snow together!",
                "A carrot, a scarf, and almost done...", "Hooray! Our friend is back!"]
    c.put(2, 15, captions[step], "sky")
    c.put(2, 16, "A little winter story  |  Ctrl+C to leave", "ground")
    return c.render()


def main():
    parser = argparse.ArgumentParser(description="Watch a snowman melt and return.")
    parser.add_argument("--once", action="store_true", help="print the finished snowman")
    args = parser.parse_args()
    if args.once:
        print(frame(7))
        return
    try:
        sys.stdout.write("\033[?25l\033[2J")
        step = 0
        while True:
            sys.stdout.write("\033[H" + frame(step) + "\n")
            sys.stdout.flush()
            step += 1
            time.sleep(1.2)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
