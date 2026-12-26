"""A toymaker carving a small horse at a snowy Christmas market."""
import random
import sys
import time

WIDTH, HEIGHT = 60, 18
CARVE, ADMIRE = 150, 40          # frames spent carving, then admiring
FPS = 10
STILL = CARVE - 8                # --once: the last touches, knife in hand

SKY, WALL, PLANK, POST = 17, 52, 58, 94
SNOW, WHITE, RED, GREEN = 254, 231, 160, 28
WOOD, GRAIN, PALE, GOLD = 180, 137, 223, 220

COLOURS = {
    "R": RED, "W": WHITE, "S": 216, "P": 209, "K": 16, "G": GREEN,
    "g": 22, "A": 130, "a": 94, "H": WOOD, "M": 130, "N": GRAIN,
    "D": 94, "Y": GOLD, "B": 39, "s": SNOW, "c": 250, "L": 223,
}

# The horse looks left, toward its maker.
HORSE = (
    "....H..H..........",
    "....HHMHM.........",
    "...HHHHHMM........",
    "..HHKHHHHMM.......",
    ".HHHHHHHHMM.......",
    "HHHHHHHHHHMM......",
    "NHHH..HHHHMMM.....",
    "......HHHHHHHHHMM.",
    "......HHHHHHHHHHMM",
    "......HHHHHHHHHHMM",
    ".......HHHHHHHHH.M",
    ".......HHHHHHHHH.M",
    "......HH.NN..HH.NN",
    "......HH.NN..HH.NN",
    "......DD.DD..DD.DD",
)
HORSE_X, HORSE_Y = 28, 13

MAKER = (
    "................",
    ".....aaaaa......",
    "...aaaaaaaaa....",
    "..aaaaaaaaaaaa..",
    "...ccSSSSSS.....",
    "...cSLLLLLLL....",
    "...cSLKLLKLS....",
    "...cSLLLSLLSS...",
    "....PSSSSPPS....",
    ".....cccccc.....",
    ".....SccccS.....",
    "......SSSS......",
    ".GGGWWSSSWWG....",
    "GGGGGWWWWGGGG...",
    "GGGAAAAAAGGGG...",
    "GGgAAAAAAAgGG...",
    "GGgAAaaaAAgGG...",
    "GGgAAaaaAAgG....",
)
MAKER_X, MAKER_Y = 10, 10

TOYS = (
    (25, 6, ("..G..", ".GGG.", "GGGGG", "..a..")),
    (33, 7, (".RR.", "RWRR", ".RR.")),
    (40, 7, ("BB...", "BBRRR", "K.K.K")),
)


def carve_order():
    """Cells of the wooden block around the horse, outermost cut first."""
    filled = {(x, y) for y, row in enumerate(HORSE)
              for x, c in enumerate(row) if c != "."}
    spare = [(x, y) for y in range(len(HORSE)) for x in range(len(HORSE[0]))
             if (x, y) not in filled]
    rng = random.Random(5)
    def depth(cell):
        x, y = cell
        return min(abs(x - a) + abs(y - b) for a, b in filled)
    return sorted(spare, key=lambda c: (-depth(c), rng.random()))


ORDER = carve_order()


def progress(frame):
    """How much of the carving is done, from 0.0 to 1.0."""
    return min(1.0, (frame % (CARVE + ADMIRE)) / CARVE)


def caption(p):
    if p >= 1:
        return "A little horse, ready for someone's stocking"
    if p < 0.3:
        return "A block of pear wood, and a sharp little knife"
    if p < 0.7:
        return "Curl by curl, a horse is waking up"
    return "Gently now... just the nose and the hooves"


def put(px, x, y, colour):
    if 0 <= x < WIDTH and 0 <= y < HEIGHT * 2:
        px[y][x] = colour


def rect(px, x, y, w, h, colour):
    for j in range(y, y + h):
        for i in range(x, x + w):
            put(px, i, j, colour)


def sprite(px, x, y, rows):
    for j, row in enumerate(rows):
        for i, c in enumerate(row):
            if c != ".":
                put(px, x + i, y + j, COLOURS[c])


def background(px, frame):
    rect(px, 0, 0, WIDTH, 36, SKY)
    # fir trees with fairy lights on both sides of the stall
    for cx in (2, 57):
        for y in range(16, 32):
            half = (y - 16) % 6 // 2 + (y - 16) // 6
            rect(px, cx - half, y, half * 2 + 1, 1, 22)
        rect(px, cx, 32, 1, 1, 94)
        for n, (dx, y) in enumerate(((0, 19), (-1, 23), (1, 26), (-2, 30), (2, 31))):
            lit = (frame // 4 + n) % 3
            put(px, cx + dx, y, (GOLD, RED, 39)[lit])
    # the stall
    rect(px, 8, 4, 44, 29, WALL)
    for x in range(13, 52, 7):
        rect(px, x, 4, 1, 29, 88 if x % 2 else 52)
    for x in (6, 52):
        rect(px, x, 4, 2, 29, POST)
    # shelf of finished toys
    rect(px, 24, 10, 23, 1, PLANK)
    for x, y, rows in TOYS:
        sprite(px, x, y, rows)
    # striped awning with snow on top
    for x in range(4, 56):
        stripe = RED if (x - 4) // 4 % 2 == 0 else WHITE
        rect(px, x, 1, 1, 4, stripe)
        if (x - 4) % 4 in (1, 2):
            put(px, x, 5, stripe)
        put(px, x, 0, SNOW)
        if (x * 7) % 5 < 2:
            put(px, x, 1, SNOW)
    # lantern, with a flickering flame
    flame = (GOLD, 214, 228)[(frame // 3) % 3]
    rect(px, 49, 5, 1, 4, 240)
    rect(px, 47, 9, 5, 1, 240)
    rect(px, 47, 10, 5, 4, 214)
    rect(px, 48, 10, 3, 4, flame)
    rect(px, 49, 11, 1, 2, WHITE)
    rect(px, 47, 14, 5, 1, 240)
    # snowy ground
    rect(px, 0, 33, WIDTH, 3, SNOW)
    for x in range(0, WIDTH, 5):
        put(px, x + 1, 33, 189)


def horse(px, p):
    cut = set(ORDER[:int(len(ORDER) * p)])
    for y, row in enumerate(HORSE):
        for x, c in enumerate(row):
            if c != ".":
                colour = COLOURS[c]
                if p < 0.85 and c in "KMDN":
                    colour = WOOD      # details come last
                put(px, HORSE_X + x, HORSE_Y + y, colour)
            elif (x, y) not in cut:
                put(px, HORSE_X + x, HORSE_Y + y, GRAIN if y % 4 == 2 else WOOD)
    if p >= 1:                          # a red ribbon for the finished horse
        for x, y in ((6, 6), (7, 7), (8, 7), (9, 6), (7, 8), (6, 9)):
            put(px, HORSE_X + x, HORSE_Y + y, RED)


def maker(px, frame, p):
    sprite(px, MAKER_X, MAKER_Y, MAKER)
    hx, hy = hand(frame, p)
    # arm reaching from the shoulder to the knife hand
    for n in range(9):
        x = round(21 + (hx - 21) * n / 8)
        y = round(23 + (hy - 23) * n / 8)
        rect(px, x, y, 2, 2, GREEN)


def hand(frame, p):
    """Where the knife hand is: stroking the wood, or resting at the end."""
    if p >= 1:
        return 24, 25
    stroke = (0, 1, 2, 3, 2, 1)[frame % 6]
    return 25 + stroke, 17 + int(p * 4) + stroke // 2


def knife(px, frame, p):
    """Draw the hand and knife in front of the wood."""
    hx, hy = hand(frame, p)
    rect(px, hx, hy, 2, 2, 216)
    if p < 1:
        for n in range(1, 4):
            put(px, hx + 1 + n, hy - n // 2, 252)


def bench(px, frame, p, tip):
    rect(px, 8, 28, 44, 2, 137)
    rect(px, 8, 30, 44, 1, 94)
    for x in (10, 47):
        rect(px, x, 31, 3, 3, 94)
    # the pile of shavings grows as the horse appears
    rng = random.Random(9)
    for n in range(int(p * 46)):
        x = 26 + int(rng.triangular(0, 22, 6))
        put(px, x, 27 if n < 30 else 27 - rng.randrange(2), (PALE, WOOD)[n % 2])
    if p < 1:                           # curls falling from the knife
        for n in range(4):
            age = (frame + n * 3) % 12
            x = tip[0] - 2 + (n % 3) * 2 - age // 4
            y = tip[1] + age
            if y < 28:
                put(px, x, y, PALE)


def snow(px, frame):
    rng = random.Random(12)
    for n in range(46):
        side = rng.randrange(8) if n % 2 else 52 + rng.randrange(8)
        x = side if n < 40 else rng.randrange(WIDTH)
        y = (rng.randrange(33) + frame // (2 + n % 2)) % 33
        x = (x + ((frame // 8 + n) % 2)) % WIDTH
        outside = x < 6 or x >= 54
        if outside:
            put(px, x, y, WHITE if n % 3 else 153)


def sparkles(frame, p):
    if p < 1:
        return []
    spots = ((27, 7), (45, 8), (37, 6), (47, 12), (29, 10))
    return [(x, y, "✦" if (frame // 3 + i) % 2 else "·")
            for i, (x, y) in enumerate(spots) if (frame // 3 + i) % 3]


def scene(frame):
    """Return the pixels and the text overlays for one frame."""
    p = progress(frame)
    px = [[SKY] * WIDTH for _ in range(HEIGHT * 2)]
    background(px, frame)
    maker(px, frame, p)
    hx, hy = hand(frame, p)
    bench(px, frame, p, (hx + 4, hy))
    horse(px, p)                        # in front, so the hooves stay clear
    knife(px, frame, p)
    snow(px, frame)
    text = {}

    def write(x, y, words, colour, back=None):
        for i, c in enumerate(words):
            if 0 <= x + i < WIDTH:
                under = back if back is not None else px[y * 2][x + i]
                text[(x + i, y)] = (c, colour, under)

    write(22, 1, " * WOODEN TOYS * ", GOLD, 22)
    for x, y, c in sparkles(frame, p):
        write(x, y, c, GOLD)
    words = caption(p)
    write((WIDTH - len(words)) // 2, 17, words, 18, SNOW)
    return px, text


def render(frame):
    """One frame as HEIGHT lines of ANSI text, two pixels to a character."""
    px, text = scene(frame)
    lines = []
    for row in range(HEIGHT):
        out, last = [], None
        for x in range(WIDTH):
            if (x, row) in text:
                char, fg, bg = text[(x, row)]
            else:
                fg, bg = px[row * 2][x], px[row * 2 + 1][x]
                char = " " if fg == bg else "▀"
            if (fg, bg) != last:
                out.append(f"\x1b[38;5;{fg};48;5;{bg}m")
                last = (fg, bg)
            out.append(char)
        lines.append("".join(out) + "\x1b[0m")
    return lines


def animate():
    out = sys.stdout
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        frame = 0
        while True:
            out.write("\x1b[H" + "\n".join(render(frame)))
            out.flush()
            time.sleep(1 / FPS)
            frame += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    if "--once" in argv:
        print("\n".join(render(STILL)))
    else:
        animate()


if __name__ == "__main__":
    main(sys.argv[1:])
