"""A row of nutcracker soldiers marching past a snowy village at night.

Each character cell holds two pixels (the upper half block), so the
60 x 18 screen is a 60 x 36 pixel canvas.
"""
import shutil
import signal
import sys
import time

WIDTH, ROWS = 60, 18
HEIGHT = ROWS * 2
SPACING = 15          # pixels between soldiers; four fill the screen exactly
ONCE_FRAME = 1        # a full stride, jaws open, all four fully in view
DELAY = 0.14

# 256-colour palette
COLOURS = {
    "K": 233, "G": 220, "g": 178, "W": 255, "w": 146, "S": 223, "E": 17,
    "P": 210, "M": 94, "m": 52, "B": 130, "s": 252, "R": 160, "r": 124,
    "U": 27, "u": 19, "N": 29, "n": 22,
}
# coat, coat shadow for each soldier in turn
UNIFORMS = [("R", "r"), ("U", "u"), ("N", "n"), ("U", "u")]

# C = coat, c = coat shadow; drawn facing right
BODY = [
    ".....CC.....",
    "....CCCC....",
    "...KKCCKK...",
    "...KKKKKK...",
    "...KKKGKK...",
    "...KKGGGK...",
    "...KKKGKK...",
    "...gGGGGGg..",
    "..WWSSSSSS..",
    "..WWSESSES..",
    "..WWPSSSPP..",
    "..WWMMMMMM..",
    "..wWSWWWWS..",
    "..wWWWWWWW..",
    "..GGcWWWCGG.",
    "...cCCGCCC..",
    "...cGGCGGC..",
    "...cCCGCCC..",
    "...cGGCGGC..",
    "...KKKGGKK..",
    "...cCCCCCC..",
]
MOUTH_OPEN = {12: "..wWSmmmmS..", 13: "..wWWWWWWW.."}

# Each step: (back leg offsets, front leg offsets) from the hip, knee to boot
STRIDES = [(-3, 3), (-1, 1), (3, -3), (1, -1)]


def soldier(step, index=0):
    """Return {(x, y): colour key} for one soldier, 30 pixels tall."""
    coat, shade = UNIFORMS[index % len(UNIFORMS)]
    step %= len(STRIDES)
    pixels = {}

    def put(x, y, key):
        pixels[(x, y)] = {"C": coat, "c": shade}.get(key, key)

    for y in range(8, 22):                      # musket on the back shoulder
        put(1, y, "s" if y < 11 else "B")

    back, front = STRIDES[step]
    for hip, reach, cloth in ((4, back, "w"), (6, front, "W")):
        lift = 1 if step % 2 and cloth == ("W" if step == 1 else "w") else 0
        for i in range(8 - lift):
            x = hip + round(reach * i / 7)
            key = cloth if i < 4 else "K"
            put(x, 21 + i, key)
            put(x + 1, 21 + i, key)
        put(hip + reach + 2, 28 - lift, "K")    # toe points forward

    for y, row in enumerate(BODY):
        if step % 2 == 0:
            row = MOUTH_OPEN.get(y, row)        # the jaw clacks on each stamp
        for x, key in enumerate(row):
            if key != ".":
                put(x, y, key)

    swing = (2, 1, -1, 0)[step]                 # arm swings against the legs
    for i in range(5):
        x = 8 + round(swing * i / 4)
        put(x, 15 + i, coat)
        put(x + 1, 15 + i, shade if i < 4 else "G")
    put(8 + swing, 20, "W")
    put(9 + swing, 20, "W")
    put(1, 19, "S")                             # hand holding the musket
    put(2, 19, "S")
    return pixels


def background(frame):
    """Sky, stars, moon, village, street and falling snow."""
    canvas = []
    for y in range(HEIGHT):
        sky = 17 if y < 12 else 18 if y < 22 else 54
        canvas.append([sky] * WIDTH)

    for i in range(22):                         # twinkling stars
        x, y = (i * 37 + 5) % WIDTH, (i * 11 + 1) % 17
        if (frame // 3 + i) % 7:
            canvas[y][x] = 252 if i % 3 else 229

    for y in range(1, 8):                       # crescent moon
        for x in range(49, 57):
            if (x - 52) ** 2 + (y - 4) ** 2 <= 9 and (x - 54) ** 2 + (y - 3) ** 2 > 7:
                canvas[y][x] = 230

    for left, top, wide in ((0, 24, 9), (10, 21, 8), (19, 26, 10), (30, 23, 7),
                            (38, 25, 11), (50, 20, 10)):
        for y in range(top, 33):
            roof = max(0, top + 3 - y)
            for x in range(left + roof, left + wide - roof):
                if y < top + 2:
                    colour = 189                # snow on the roof
                elif (x - left) % 3 == 1 and y % 4 == 1 and x < left + wide - 1:
                    colour = 214                # lit window
                else:
                    colour = 60
                canvas[y][x] = colour

    for y in range(33, HEIGHT):                 # snowy cobbles slide by
        for x in range(WIDTH):
            if y == 33:
                colour = 255
            else:
                colour = 250 if (x - frame + (y % 2) * 3) % 6 == 0 else 253
            canvas[y][x] = colour
    return canvas


def snow(canvas, frame):
    for i in range(34):
        x = (i * 23 + (frame + i) // 6 % 3) % WIDTH
        y = (i * 13 + frame // (1 + i % 2)) % 34
        if canvas[y][x] in (17, 18, 54, 60):   # never in front of a soldier
            canvas[y][x] = 255


def scene(frame):
    """The full 60 x 36 canvas of 256-colour numbers for one frame."""
    canvas = background(frame)
    for index in range(WIDTH // SPACING):
        left = index * SPACING + frame
        step = (frame // 2 + index % 2 * 2) % 4
        top = 5 - (step % 2)                    # a little bob mid-stride
        pixels = soldier(step, index)
        for x in range(0, 12):                  # shadow on the snow
            canvas[34][(left + x) % WIDTH] = 146
        for (x, y), key in pixels.items():
            canvas[top + y][(left + x) % WIDTH] = COLOURS[key]
    snow(canvas, frame)
    return canvas


def render(frame, width=WIDTH, rows=ROWS):
    """Return the frame as lines of ANSI text, cropped to width x rows."""
    canvas = scene(frame)
    width, rows = max(0, min(width, WIDTH)), max(0, min(rows, ROWS))
    lines = []
    for row in range(ROWS - rows, ROWS):        # keep the street when cropping
        line, last = [], None
        for x in range(width):
            pair = canvas[row * 2][x], canvas[row * 2 + 1][x]
            if pair != last:
                line.append("\x1b[38;5;%d;48;5;%dm" % pair)
                last = pair
            line.append("\u2580")
        lines.append("".join(line) + "\x1b[0m")
    return lines


def animate(out):
    out.write("\x1b[?1049h\x1b[?25l")
    try:
        frame, size = 0, None
        while True:
            now = shutil.get_terminal_size((WIDTH, ROWS))
            if now != size:
                size = now
                out.write("\x1b[2J")
            lines = render(frame, size.columns, size.lines)
            out.write("\x1b[H" + "\n".join(lines))
            out.flush()
            frame += 1
            time.sleep(DELAY)
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if "--once" in argv:
        print("\n".join(render(ONCE_FRAME)))
        return 0
    signal.signal(signal.SIGINT, signal.default_int_handler)
    try:
        animate(sys.stdout)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
