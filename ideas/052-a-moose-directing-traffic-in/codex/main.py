"""A snowy crossing, carefully managed by a helpful moose."""
import argparse
import sys
import time

WIDTH, HEIGHT = 59, 17
RESET = "\033[0m"
COLORS = {
    "snow": "\033[96m", "title": "\033[1;97m", "tree": "\033[32m",
    "moose": "\033[33m", "vest": "\033[1;93m", "road": "\033[90m",
    "car": "\033[91m", "light": "\033[1;92m", "sign": "\033[1;91m",
}


def render(frame=0):
    """Return one complete frame, with ANSI escapes and no cursor controls."""
    canvas = [[(" ", None) for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(x, y, text, color):
        if 0 <= y < HEIGHT:
            for offset, char in enumerate(text):
                if 0 <= x + offset < WIDTH:
                    canvas[y][x + offset] = (char, color if char != " " else None)

    # Snow drifts across the sky, behind the scenery.
    for i in range(68):
        x = (i * 23 + (i // 7) * 3 + frame * (1 + i % 2)) % WIDTH
        y = (i * 7 + i // 8 + frame // (2 + i % 3)) % 12
        put(x, y, "." if i % 3 else "*", "snow")

    put(2, 0, "THE GREAT SNOW CROSSING", "title")
    put(38, 0, "*  SLOW & STEADY  *", "snow")
    for x, y in [(2, 5), (48, 4), (53, 7)]:
        put(x, y, "  /\\", "tree")
        put(x, y + 1, " /  \\", "tree")
        put(x, y + 2, "/_ /_\\", "tree")
        put(x, y + 3, "  ||", "tree")

    # Antlers, face, outstretched arms and reflective vest.
    for y, line in enumerate([
        r"  \  /\  /",
        r"   \/  \/",
        r"    |  |",
        r"   (o  o)",
        r"    \__/",
        r" --/|##|\--",
        r"  / |##| \  [STOP]",
        r"    |##|",
        "    /  \\",
        "   /    \\",
    ], 2):
        put(23, y, line, "moose")
    put(28, 7, "##", "vest")
    put(28, 8, "##", "vest")
    put(28, 9, "##", "vest")
    put(35, 8, "[STOP]", "sign")
    put(0, 12, "___________________________________________________________", "snow")
    # The car waits at the crossing and gently inches forward.
    car_x = 3 + min(frame % 16, 7)
    put(car_x, 10, "   ____", "car")
    put(car_x, 11, " _/[]__\\_", "car")
    put(car_x, 12, "|__o___o__|", "car")
    put(car_x + 11, 12, "*", "light")
    put(0, 14, "- - - - - - - - - - - - - - - - - - - - - - - - - - -", "road")
    put(3, 16, "SNOW PATROL", "vest")
    put(35, 16, "Thanks for waiting!", "title")

    lines = []
    for row in canvas:
        result, active = [], None
        for char, color in row:
            if color != active:
                result.append(COLORS[color] if color else RESET)
                active = color
            result.append(char)
        result.append(RESET)
        lines.append("".join(result).rstrip())
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true", help="print one still picture")
    args = parser.parse_args()
    if args.once:
        print(render())
        return
    try:
        sys.stdout.write("\033[?25l\033[2J")
        frame = 0
        while True:
            sys.stdout.write("\033[H" + render(frame))
            sys.stdout.flush()
            frame += 1
            time.sleep(0.15)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\033[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
