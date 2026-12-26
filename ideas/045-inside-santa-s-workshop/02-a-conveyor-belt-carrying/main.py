"""A little teddy-bear production line for a narrow terminal."""
import argparse
import sys
import time

WIDTH, HEIGHT = 58, 18
RESET = "\033[0m"
GOLD = "\033[38;5;221m"
RED = "\033[38;5;203m"
GREEN = "\033[38;5;114m"
BROWN = "\033[38;5;180m"
CREAM = "\033[38;5;230m"
BLUE = "\033[38;5;110m"


def frame(tick=0):
    """Return one complete ANSI-coloured frame, with no terminal controls."""
    chars = [[" "] * WIDTH for _ in range(HEIGHT)]
    colors = [[CREAM] * WIDTH for _ in range(HEIGHT)]

    def put(x, y, text, color=CREAM, left=0, right=WIDTH):
        for i, char in enumerate(text):
            col = x + i
            if left <= col < right and 0 <= col < WIDTH and 0 <= y < HEIGHT:
                chars[y][col] = char
                colors[y][col] = color

    put(0, 0, "╔" + "═" * 56 + "╗", GOLD)
    put(0, 1, "║", GOLD); put(57, 1, "║", GOLD)
    put(3, 1, "✦  S A N T A ' S   W O R K S H O P  ✦", RED)
    put(46, 1, "EST. 25", GREEN)
    put(0, 2, "╠" + "═" * 56 + "╣", GOLD)
    put(0, 3, "║", GOLD); put(57, 3, "║", GOLD)
    put(3, 3, "TOY DEPARTMENT", GREEN)
    put(39, 3, "✧  ✦  ✧", GOLD)
    put(0, 4, "║", GOLD); put(57, 4, "║", GOLD)
    put(3, 4, "Teddy bear express", CREAM)
    put(35, 4, "┌─ READY FOR HUGS ─┐", GREEN)
    put(35, 5, "└──────────────────┘", GREEN)
    put(0, 5, "║", GOLD); put(57, 5, "║", GOLD)
    for y in range(6, 13):
        put(0, y, "║", GOLD); put(57, y, "║", GOLD)
    put(4, 6, "✧", GOLD); put(52, 6, "✧", GOLD)
    # Bears move together through the loading area; clip at its edges.
    bear = ("ʕ •ᴥ• ʔ", " /|♥|\\ ", "  / \\  ")
    for x in range(-14 + (tick % 19), 57, 19):
        for row, art in enumerate(bear):
            put(x, 8 + row, art, BROWN if row != 1 else RED, 3, 55)
    put(2, 11, "╭" + "━" * 52 + "╮", BLUE)
    put(2, 12, "┃" + "".join("›" if (i - tick) % 6 == 0 else "─" for i in range(52)) + "┃", BLUE)
    put(2, 13, "╰" + "━" * 52 + "╯", BLUE)
    put(0, 13, "║", GOLD); put(57, 13, "║", GOLD)
    put(0, 14, "║", GOLD); put(57, 14, "║", GOLD)
    put(6, 14, "◉", GOLD); put(19, 14, "◉", GOLD); put(36, 14, "◉", GOLD); put(49, 14, "◉", GOLD)
    put(0, 15, "║", GOLD); put(57, 15, "║", GOLD)
    put(4, 15, "MADE WITH CARE", GREEN); put(38, 15, "NEXT STOP: JOY!", RED)
    put(0, 16, "╚" + "═" * 56 + "╝", GOLD)
    put(4, 17, "✦  A little hug in every delivery  ✦", GOLD)

    lines = []
    for row, shades in zip(chars, colors):
        line = ""
        current = None
        for char, color in zip(row, shades):
            if color != current:
                line += color
                current = color
            line += char
        lines.append(line.rstrip() + RESET)
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one still picture")
    args = parser.parse_args()
    if args.once:
        print(frame(3))
        return
    try:
        sys.stdout.write("\033[?25l\033[2J")
        tick = 0
        while True:
            sys.stdout.write("\033[H" + frame(tick))
            sys.stdout.flush()
            tick += 1
            time.sleep(0.18)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
