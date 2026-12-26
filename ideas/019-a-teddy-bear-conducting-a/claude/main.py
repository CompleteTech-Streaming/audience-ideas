"""A teddy bear conducting a brass band of toys, in a 60 x 18 terminal."""

import sys
import time

WIDTH, HEIGHT = 60, 18
FRAME_SECONDS = 0.15
TICKS_PER_BEAT = 4
ONCE_TICK = 61  # baton raised high, bells ringing, notes in the air

# Colour letters used in the masks, as 256-colour codes.
COLOURS = {
    "w": 255, "g": 220, "G": 178, "r": 196, "R": 124, "b": 39, "B": 25,
    "t": 173, "T": 130, "m": 223, "k": 240, "s": 250, "n": 34, "p": 213,
    "f": 216, "d": 94, "c": 51,
}

# Each sprite is (art rows, mask rows). A mask letter colours the same cell.
BEAR = (
    [r" (\.---./) ",
     r" /  o o  \ ",
     r"|   (Y)   |",
     r" \  `-'  / ",
     r"  '-►◆◄-'  ",
     r"  /  :  \  ",
     r" |   :   | ",
     r" (__/ \__) "],
    ["  ttttttt  ",
     " t  w w  t ",
     "t   mdm   t",
     " t  mmm  t ",
     "  ttrrrtt  ",
     "  t  g  t  ",
     " t   g   t ",
     " mmm   mmm "],
)

# Arm and baton for each beat of a 4/4 bar: down, left, right, up.
# Entries are (dx, dy, text, mask), relative to the bear's top left corner.
BATON = [
    [(9, 4, "\\", "t"), (10, 5, "\\", "w"), (11, 6, "*", "g")],
    [(0, 4, "__", "tt"), (-2, 4, "──", "ww"), (-3, 4, "*", "g")],
    [(9, 4, "__", "tt"), (11, 4, "──", "ww"), (13, 4, "*", "g")],
    [(9, 4, "_/", "tt"), (11, 3, "/", "w"), (12, 2, "*", "g")],
]

SOLDIER = (
    ["  _█_    ",
     " |███|   ",
     " (o.o)   ",
     " /|=o==═<",
     "  |_|    ",
     "  / \\    "],
    ["  kgk    ",
     " kkkkk   ",
     " fffff   ",
     " rrgggggg",
     "  rrr    ",
     "  b b    "],
)

ROBOT = (
    ["   _i_  __",
     "  [o o](  )",
     "  [_=_] || ",
     " /[▪▪▪]=╯| ",
     "  [___]──╯ ",
     "   d b     "],
    ["   sss  gg",
     "  scscsg  g",
     "  sssss gg ",
     " ssrgnsgGg ",
     "  sssssGGG ",
     "   k k     "],
)

BUNNY = (
    ["      (\\(\\ ",
     "      (-.-)",
     ">═════o=|) ",
     "   ╰───╯|\\ ",
     "       (_) ",
     "       \" \" "],
    ["      wpwp ",
     "      wkpkw",
     "ggggggwgpp ",
     "   GGGGGpp ",
     "       ppp ",
     "       w w "],
)

JACK = (
    ["     *   ",
     "    /^\\  ",
     "   (^o^) ",
     ">══o=/   ",
     "   [≈≈≈] ",
     "   [_☆_] "],
    ["     g   ",
     "    nrn  ",
     "   fffff ",
     "gggfgf   ",
     "   bsssb ",
     "   bbgbb "],
)

# name, sprite, x, y, bell position, beats played, note colour
PLAYERS = [
    ("soldier", SOLDIER, 1, 7, (8, 3), (0, 1, 2), "r"),
    ("robot", ROBOT, 11, 9, (9, 1), (0, 2), "c"),
    ("bunny", BUNNY, 40, 9, (0, 2), (1, 3), "p"),
    ("jack", JACK, 51, 7, (0, 3), (0, 2, 3), "n"),
]
BEAR_X, BEAR_Y = 25, 7


class Canvas:
    def __init__(self):
        self.cells = [[(" ", None)] * WIDTH for _ in range(HEIGHT)]

    def put(self, x, y, text, colour):
        """Write text in one colour. Anything off the screen is clipped."""
        for i, char in enumerate(text):
            if 0 <= x + i < WIDTH and 0 <= y < HEIGHT:
                self.cells[y][x + i] = (char, colour)

    def sprite(self, x, y, sprite):
        for dy, (row, mask) in enumerate(zip(*sprite)):
            for dx, (char, colour) in enumerate(zip(row, mask)):
                if char != " ":
                    self.put(x + dx, y + dy, char, colour.strip() or None)

    def text(self):
        return "\n".join("".join(c for c, _ in row) for row in self.cells)

    def ansi(self):
        lines = []
        for row in self.cells:
            parts, current = [], None
            for char, colour in row:
                if char != " " and colour != current:
                    parts.append(f"\x1b[38;5;{COLOURS[colour]}m" if colour else "\x1b[39m")
                    current = colour
                parts.append(char)
            lines.append("".join(parts).rstrip() + "\x1b[0m")
        return "\n".join(lines)


def beat_in_bar(tick):
    return tick // TICKS_PER_BEAT % 4


def draw_scenery(canvas, tick):
    # A garland of blinking lights.
    canvas.put(0, 0, "‿" * WIDTH, "n")
    for i, x in enumerate(range(2, WIDTH, 5)):
        lit = (i + tick // TICKS_PER_BEAT) % 2 == 0
        canvas.put(x, 0, "●" if lit else "○", "rgbp"[i % 4])
    # Red curtains at both edges.
    for y in range(1, 7):
        canvas.put(0, y, "▌" if y < 6 else "◣", "R")
        canvas.put(WIDTH - 1, y, "▐" if y < 6 else "◢", "R")
    title = "♬  THE  TOYBOX  BRASS  BAND  ♬"
    canvas.put((WIDTH - len(title)) // 2, 2, title, "g")
    # Risers under the players, a podium under the bear, and the stage.
    for x in (1, 50):
        canvas.put(x, 13, "▀" * 9, "T")
        canvas.put(x, 14, " ░░░░░░░ ", "d")
    canvas.put(BEAR_X - 1, 15, "▄" + "█" * 11 + "▄", "R")
    canvas.put(BEAR_X + 3, 15, " ♥♥♥ ", "g")
    canvas.put(0, 16, "▀" * WIDTH, "T")


def draw_notes(canvas, tick):
    """Every note played in the last few beats drifts up from its bell."""
    this_beat = tick // TICKS_PER_BEAT
    for _, _, x, y, (bx, by), beats, colour in PLAYERS:
        inward = 1 if x < BEAR_X else -1
        for beat in range(max(0, this_beat - 3), this_beat + 1):
            if beat % 4 not in beats:
                continue
            age = tick - beat * TICKS_PER_BEAT
            # Two notes per blow: one climbs quickly, one trails behind it.
            for lag, speed, spread in ((0, 3, 2), (3, 2, 4)):
                if age < lag:
                    continue
                risen = age - lag
                column = x + bx + inward * (risen * spread // 6)
                row = y + min(by, 1) - 1 - risen * speed // 4
                if row >= 3:  # fade out before reaching the title
                    column += (0, 1, 1, 0)[(risen // 2 + beat) % 4]
                    canvas.put(column, row, "♪♫"[(beat + lag) % 2], colour)


def render(tick):
    canvas = Canvas()
    draw_scenery(canvas, tick)
    draw_notes(canvas, tick)
    beat = beat_in_bar(tick)
    for _, sprite, x, y, (bx, by), beats, colour in PLAYERS:
        canvas.sprite(x, y, sprite)
        if beat in beats and tick % TICKS_PER_BEAT < 2:  # the bell rings out
            canvas.put(x + bx, y + by, "◉", "w")
    canvas.sprite(BEAR_X, BEAR_Y, BEAR)
    for dx, dy, text, mask in BATON[beat]:
        for i, (char, colour) in enumerate(zip(text, mask)):
            canvas.put(BEAR_X + dx + i, BEAR_Y + dy, char, colour)
    count = "  ".join(f"[{n}]" if n == beat + 1 else f" {n} " for n in range(1, 5))
    canvas.put((WIDTH - len(count)) // 2, 17, count, "w")
    return canvas


def animate(out):
    # Alternate screen, hidden cursor. Both are undone however we leave.
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        tick = 0
        while True:
            frame = render(tick).ansi().replace("\n", "\x1b[K\n")
            out.write("\x1b[H" + frame + "\x1b[K")
            out.flush()
            time.sleep(FRAME_SECONDS)
            tick += 1
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--once" in argv:
        print(render(ONCE_TICK).ansi())
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main()
