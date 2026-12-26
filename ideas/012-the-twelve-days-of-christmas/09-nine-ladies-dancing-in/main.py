"""Nine ladies dancing: the ninth day of Christmas, in a 60 by 18 terminal."""

import shutil
import sys
import time

WIDTH, HEIGHT = 60, 18
COUNT = 9
FIRST_X, SPACING = 3, 6  # nine 5-wide ladies, one space apart, centred
FLOOR = 13
STILL_TICK = 4  # the moment shown by --once

# Each pose is six rows of five characters: two of arms, waist, skirt, hem, feet.
POSES = {
    "up":    ("\\ o /", " \\█/ ", "  █  ", " ▟█▙ ", "▟███▙", " ╱ ╲ "),
    "left":  ("\\ o  ", " \\█─╮", "  █  ", " ▟█▙ ", "▟███▘", " ╱ │ "),
    "open":  ("  o  ", "╰─█─╯", "  █  ", " ▟█▙ ", "▝███▘", "  ╨  "),
    "right": ("  o /", "╭─█/ ", "  █  ", " ▟█▙ ", "▝███▙", " │ ╲ "),
    "bow":   ("     ", "  o  ", "╭─█─╮", " ▟█▙ ", "▟███▙", "  ╨  "),
}
DANCE = ("open", "left", "up", "right", "open", "right", "up", "left", "bow")
LEAP = "up"  # in this pose a lady leaves the floor

DRESSES = (196, 208, 220, 118, 48, 45, 75, 171, 205)
HAIR_SKIN = (223, 180, 137, 216, 94, 223, 173, 130, 180)
GOLD, WHITE, GREEN, RED, GREY, WOOD = 220, 255, 34, 196, 244, 137


def pose_of(lady, tick):
    """The pose travels down the line, one lady after the next."""
    return DANCE[(tick - lady) % len(DANCE)]


def put(grid, x, y, text, colour, bold=False):
    """Write text into the grid; spaces are see-through, the edges clip."""
    for i, char in enumerate(text):
        if char != " " and 0 <= x + i < WIDTH and 0 <= y < HEIGHT:
            grid[y][x + i] = (char, colour, bold)


def centre(grid, y, text, colour, bold=False):
    x = (WIDTH - len(text)) // 2
    for i, char in enumerate(text):
        grid[y][x + i] = (char, colour, bold)


def draw_sky(grid, tick):
    # Garland of fir swags with twinkling baubles.
    for x in range(WIDTH):
        put(grid, x, 0, "╲_╱▔"[x % 4] if x % 6 else "●", GREEN)
        if x % 6 == 0:
            lit = (RED, GOLD, 45)[(x // 6 + tick // 2) % 3]
            put(grid, x, 0, "●", lit, True)
    # Snow drifting down, above the dancers' heads.
    for n in range(22):
        x = (n * 23 + 5 + (tick // 3 + n) % 3) % WIDTH
        y = 1 + (n * 5 + tick // 2) % 5
        put(grid, x, y, "·*."[n % 3], (WHITE, 153, GREY)[n % 3])


def draw_chandeliers(grid, tick):
    for n, x in enumerate((7, 27, 47)):
        for i, flame in enumerate((0, 2, 4)):
            put(grid, x + flame, 4, "¡", (GOLD, 208, 229)[(tick + i + n) % 3], True)
        put(grid, x, 5, "╰─┸─╯", GOLD)


def draw_lady(grid, lady, tick):
    name = pose_of(lady, tick)
    x = FIRST_X + lady * SPACING
    top = FLOOR - 6 - (name == LEAP)
    dress, skin = DRESSES[lady], HAIR_SKIN[lady]
    for row, line in enumerate(POSES[name]):
        for i, char in enumerate(line):
            if char == " ":
                continue
            if row == 2 and i == 2:
                char, colour = "▆", GOLD  # golden sash
            elif char in "█▟▙▘▝":
                colour = dress
            elif row == 5:
                colour = WHITE
            else:
                colour = skin
            put(grid, x + i, top + row, char, colour, True)


def frame(tick):
    """The whole picture as a grid of (character, colour, bold)."""
    grid = [[(" ", None, False)] * WIDTH for _ in range(HEIGHT)]
    draw_sky(grid, tick)
    centre(grid, 2, " ✦  On the ninth day of Christmas  ✦ ", GOLD, True)
    centre(grid, 3, " my true love gave to me... ", 153)
    draw_chandeliers(grid, tick)
    for lady in range(COUNT):
        draw_lady(grid, lady, tick)

    # A polished ballroom floor that reflects each dress.
    put(grid, 0, FLOOR, "▔" * WIDTH, WOOD)
    for lady in range(COUNT):
        x = FIRST_X + lady * SPACING
        high = pose_of(lady, tick) == LEAP
        put(grid, x + 1, FLOOR + 1, " ░ " if high else "░▒░", DRESSES[lady])

    # Count the ladies, one at a time.
    counted = tick % (COUNT + 3)  # three beats with everyone lit
    for lady in range(COUNT):
        lit = counted >= COUNT or lady <= counted
        put(grid, FIRST_X + 2 + lady * SPACING, FLOOR + 2, str(lady + 1),
            DRESSES[lady] if lit else GREY, lit)

    centre(grid, 16, "♪ ♫  NINE LADIES DANCING  ♫ ♪", RED, True)
    return grid


def render(tick):
    """The picture as HEIGHT lines of text with ANSI colours."""
    lines = []
    for row in frame(tick):
        parts, current = [], None
        for char, colour, bold in row:
            style = (colour, bold)
            if style != current:
                code = "0" + (";1" if bold else "")
                if colour is not None:
                    code += f";38;5;{colour}"
                parts.append(f"\x1b[{code}m")
                current = style
            parts.append(char)
        lines.append("".join(parts) + "\x1b[0m")
    return lines


def animate(out, sleep=time.sleep):
    """Dance until Ctrl+C, then give the terminal back as it was."""
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[2J")
        tick, last_size = 0, None
        while True:
            size = shutil.get_terminal_size()
            if size != last_size:
                out.write("\x1b[2J")
                last_size = size
            if size.columns >= WIDTH and size.lines >= HEIGHT:
                out.write("\x1b[H" + "\n".join(render(tick)))
            else:
                out.write("\x1b[H\x1b[2JPlease make the window 60 x 18")
            out.flush()
            sleep(0.3)
            tick += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        print("\n".join(render(STILL_TICK)))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main(sys.argv[1:])
