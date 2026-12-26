"""Door 9 of the advent calendar: a music box with a turning dancer."""
import os
import sys
import time

W, H = 60, 18
RESET = "\033[0m"

GOLD, DIM_GOLD, RED, DARK_RED = 220, 136, 160, 88
PINK, ROSE, SKIN, HAIR = 218, 205, 223, 130
GLASS, SHINE, WHITE, GREY, GREEN, BLUE = 67, 153, 255, 244, 34, 111

# The dancer: half a turn, front to back. Every row is 11 columns wide.
FRONT = ["     ▄     ", "  ╭ (\") ╮  ", "  ╰─▜█▛─╯  ", "    ▐█▌    ",
         "◢▓▓▓███▓▓▓◣", "    ╱ │    ", "    ╲_│    ", "      ▼    "]
QUARTER = ["     ▄     ", "    (\"/ ╮  ", "  ╭──▜▛─╯  ", "    ▐█▌    ",
           " ◢▓▓███▓▓◣ ", "     │╲    ", "     │ ╲   ", "     ▼     "]
SIDE = ["    ▄      ", "    ▐>)    ", "     █───╴ ", "     █     ",
        "  ◢▓███▓◣  ", "     │╲__  ", "     │     ", "     ▼     "]
BACKQ = ["     ▄     ", "  ╭ ╲█)    ", "  ╰─▜█▛─╮  ", "    ▐█▌    ",
         " ◢▓▓███▓▓◣ ", "    ╱│     ", "   ╱ │     ", "     ▼     "]
BACK = ["     ▄     ", "  ╭ (█) ╮  ", "  ╰─▜█▛─╯  ", "    ▐█▌    ",
        "◢▓▓▓███▓▓▓◣", "    │ ╲    ", "    │_╱    ", "    ▼      "]

_FLIP = str.maketrans("/\\()<>╱╲╭╮╰╯◢◣▜▛▐▌╴╶", "\\/)(><╲╱╮╭╯╰◣◢▛▜▌▐╶╴")


def mirror(rows):
    return [row[::-1].translate(_FLIP) for row in rows]


TURN = [FRONT, QUARTER, SIDE, BACKQ, BACK,
        mirror(BACKQ), mirror(SIDE), mirror(QUARTER)]

# A little tune of our own: the pin heights on the drum (0-2), -1 is a rest.
TUNE = [0, -1, 1, 2, -1, 1, -1, 0, 2, -1, 2, 1, 0, -1, -1, 1,
        2, -1, 0, -1, 1, 1, -1, 2, 0, -1, 1, -1]


def blank():
    return [[(" ", None)] * W for _ in range(H)]


def put(canvas, x, y, text, colour, solid=False):
    """Write text, clipped to the canvas. Spaces are see-through unless solid."""
    for i, ch in enumerate(text):
        if 0 <= x + i < W and 0 <= y < H and (solid or ch != " "):
            canvas[y][x + i] = (ch, colour)


def snow(canvas, tick):
    for i in range(26):
        x = (i * 23 + 5) % W
        y = (i * 7 + tick // (3 + i % 3)) % (H - 1)
        put(canvas, x, y, "*" if i % 5 == 0 else ".", WHITE if i % 3 == 0 else GREY)


def lid(canvas, tick):
    """The open lid with its oval mirror, standing behind the dancer."""
    put(canvas, 16, 1, "╭" + "─" * 26 + "╮", GOLD)
    for y in range(2, 11):
        put(canvas, 16, y, "│" + " " * 26 + "│", GOLD, solid=True)
        put(canvas, 17, y, "▌", DARK_RED)
        put(canvas, 42, y, "▐", DARK_RED)
    put(canvas, 21, 2, "╭" + "─" * 16 + "╮", GLASS)
    for y in range(3, 10):
        put(canvas, 21, y, "│", GLASS)
        put(canvas, 38, y, "│", GLASS)
    put(canvas, 21, 10, "╰" + "─" * 16 + "╯", GLASS)
    # a glint that wanders across the glass
    step = (tick // 4) % 3
    put(canvas, 23 + step, 3, "╱", SHINE)
    put(canvas, 22 + step, 4, "╱", SHINE)


def dancer(canvas, tick):
    pose = TURN[(tick // 2) % len(TURN)]
    colours = [HAIR, SKIN, SKIN, ROSE, PINK, SKIN, SKIN, ROSE]
    for row, (line, colour) in enumerate(zip(pose, colours)):
        for i, ch in enumerate(line):
            shade = colour
            if row == 4:  # the tutu sparkles
                shade = WHITE if (i + tick) % 5 == 0 else PINK
            elif row == 1 and ch == "█":
                shade = HAIR
            elif row == 2 and ch in "▜█▛":
                shade = ROSE
            put(canvas, 24 + i, 3 + row, ch, shade)


def box(canvas, tick):
    """Turntable, rim, the drum window, the crank and the feet."""
    ring = "".join("o" if (i - tick) % 4 == 0 else "=" for i in range(15))
    put(canvas, 22, 11, "(" + ring + ")", SHINE)
    put(canvas, 11, 12, "▄" * 38, DIM_GOLD)
    for y in range(13, 16):
        put(canvas, 11, y, "█" + " " * 36 + "█", RED, solid=True)
    put(canvas, 14, 13, "┌" + "─" * 30 + "┐", GOLD)
    put(canvas, 14, 14, "│" + " " * 30 + "│", GOLD, solid=True)
    put(canvas, 14, 15, "└" + "─" * 30 + "┘", GOLD)
    # the pinned drum rolls past the comb
    for i in range(28):
        pin = TUNE[(i + tick) % len(TUNE)]
        ch = "-" if pin < 0 else ".•'"[pin]
        put(canvas, 16 + i, 14, ch, GREY if pin < 0 else GOLD)
    put(canvas, 16, 14, "╫", WHITE)
    for x in (12, 46):
        put(canvas, x, 14, "❄", WHITE)
    put(canvas, 11, 16, "▀" * 38, DIM_GOLD)
    put(canvas, 13, 17, "▀▀", GOLD)
    put(canvas, 45, 17, "▀▀", GOLD)
    # crank: the handle swings up, out, down and back
    dy = [-1, 0, 1, 0][(tick // 2) % 4]
    put(canvas, 49, 14, "══╣", GREY)
    put(canvas, 51, 14 + dy, "●", RED)
    if dy:
        put(canvas, 51, 14, "╝" if dy < 0 else "╗", GREY)


def notes(canvas, tick):
    """Notes float up out of the box on both sides."""
    for i in range(8):
        age = (tick // 2 + i * 3) % 12
        side = -1 if i % 2 else 1
        x = (46 if side > 0 else 12) + side * (age * 2 // 3) + (age // 2) % 2
        put(canvas, x, 11 - age, "♪♫"[i // 2 % 2], [GOLD, PINK, BLUE, GREEN][i % 4])


def scene(tick):
    canvas = blank()
    snow(canvas, tick)
    lid(canvas, tick)
    dancer(canvas, tick)
    box(canvas, tick)
    notes(canvas, tick)
    put(canvas, 18, 0, " ✦ door 9: the music box ✦ ", GOLD, solid=True)
    return canvas


def render(canvas, width=W, height=H):
    """Turn a canvas into coloured text, cut to the given size."""
    lines = []
    for row in canvas[:height]:
        parts, last = [], None
        for ch, colour in row[:width]:
            if ch != " " and colour != last:
                parts.append(f"\033[38;5;{colour}m")
                last = colour
            parts.append(ch)
        lines.append("".join(parts) + RESET)
    return "\n".join(lines)


def terminal_size():
    try:
        size = os.get_terminal_size(sys.stdout.fileno())
    except (OSError, ValueError):
        return W, H
    return size.columns or W, size.lines or H


def animate():
    out = sys.stdout
    tick = 0
    try:
        out.write("\033[?1049h\033[?25l\033[2J")
        while True:
            width, height = terminal_size()
            out.write("\033[H" + render(scene(tick), width, height) + "\033[J")
            out.flush()
            time.sleep(0.12)
            tick += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write(RESET + "\033[?25h\033[?1049l")
        out.flush()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--once" in argv:
        print(render(scene(1)))
    else:
        animate()


if __name__ == "__main__":
    main()
