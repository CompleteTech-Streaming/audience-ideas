"""A drummer rabbit leads a parade of toys through a snowy night.

Run it to watch the parade (Ctrl+C ends it), or use --once for one picture.
"""
import sys
import time

WIDTH, HEIGHT = 60, 17  # one row spare, so an 18-row terminal never scrolls
GROUND = 15

SKY, FAR, ROAD, SNOW = 17, 18, 236, 255
RED, GOLD, GREEN, BLUE, WHITE = 203, 220, 78, 75, 231
PINK, BROWN, TAN, GREY, ORANGE = 218, 137, 180, 250, 208

# Each sprite is two poses. A pose is rows of (art, colours), where every
# letter in "colours" names the colour of the character above it.
KEY = {"r": RED, "g": GOLD, "n": GREEN, "u": BLUE, "w": WHITE, "p": PINK,
       "b": BROWN, "t": TAN, "s": GREY, "o": ORANGE}

ROBOT_TOP = [("    o    ", "    r    "), ("   _|_   ", "   sss   "),
             ("  [^ ^]  ", "  suwus  "), (" o┤≡≡≡├o ", " ssgggss "),
             ("  └───┘  ", "  sssss  ")]
ROBOT = [ROBOT_TOP + [("  ╝  └╴  ", "  s  ss  ")],
         ROBOT_TOP + [("  └╴  ╝  ", "  ss  s  ")]]

DUCK_TOP = [("      __  ", "      gg  "), ("  ___( o)>", "  ggggwgoo"),
            ("  \\ <_. ) ", "  g ggg g "), ("   `---'  ", "   ggggg  ")]
DUCK = [DUCK_TOP + [("  (+) (+) ", "  rrr rrr ")],
        DUCK_TOP + [("  (*) (*) ", "  rrr rrr ")]]

BEAR_TOP = [(" (\\___/) ", " bbbbbbb "), (" ( o o ) ", " b w w b "),
            (" (  ▼  ) ", " b  t  b ")]
BEAR = [BEAR_TOP + [("o/( ♥ )\\ ", "bbb r bbb"), ("  (___)  ", "  bbbbb  "),
                    ("  d   U  ", "  t   t  ")],
        BEAR_TOP + [(" /( ♥ )\\o", " bb r bbb"), ("  (___)  ", "  bbbbb  "),
                    ("  U   b  ", "  t   t  ")]]

SOLDIER_TOP = [("  ▄█▄  ", "  rrr  "), ("  ███  ", "  uuu  "),
               (" (o o) ", " twwwt "), (" /|:|\\ ", " rrgrr "),
               ("  ═╪═  ", "  ggg  ")]
SOLDIER = [SOLDIER_TOP + [("  ┘ │  ", "  u u  ")],
           SOLDIER_TOP + [("  │ └  ", "  u u  ")]]

RABBIT_TOP = [("   () ()     ", "   ww ww     "),
              ("   || ||     ", "   wp pw     ")]
RABBIT = [RABBIT_TOP + [("  ( o.o )  o ", "  w upu w  t "),
                        ("o__/>♥<\\__/  ", "twwwrrrwwwt  "),
                        ("   ▗▄▄▄▄▄▖   ", "   wwwwwww   "),
                        ("   ▐╲╱╲╱╲▌   ", "   rgggggr   "),
                        ("   ▝▀▀▀▀▀▘   ", "   rrrrrrr   "),
                        ("    d   U    ", "    w   w    ")],
          RABBIT_TOP + [("o ( ^.^ )    ", "t w upu w    "),
                        (" \\__/>♥<\\__o ", " wwwwrrrwwwt "),
                        ("   ▗▄▄▄▄▄▖   ", "   wwwwwww   "),
                        ("   ▐╲╱╲╱╲▌   ", "   rgggggr   "),
                        ("   ▝▀▀▀▀▀▘   ", "   rrrrrrr   "),
                        ("    U   b    ", "    w   w    ")]]

# Left to right: the rabbit is in front, on the right.
PARADE = [(1, ROBOT), (11, DUCK), (22, BEAR), (33, SOLDIER), (43, RABBIT)]

HOUSES = [(0, 9, 8), (10, 7, 10), (19, 11, 9), (32, 8, 11), (42, 10, 8),
          (54, 7, 10)]  # (left, width, height)
STREET_LENGTH = 64


def blank():
    return [[(" ", WHITE, SKY) for _ in range(WIDTH)] for _ in range(HEIGHT)]


def put(canvas, x, y, char, fg, bg=None):
    """Draw one character; anything off the picture is ignored."""
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        canvas[y][x] = (char, fg, canvas[y][x][2] if bg is None else bg)


def draw_sky(canvas, tick):
    for i in range(34):
        x = (i * 23 + (tick // 6 + i) % 3) % WIDTH
        y = (i * 7 + tick // (3 + i % 2)) % GROUND
        put(canvas, x, y, "*" if i % 9 == 0 else "·", SNOW if i % 3 else 110)
    for dy, row in enumerate([" ▄█▀", "██  ", " ▀█▄"]):
        for dx, char in enumerate(row):
            if char != " ":
                put(canvas, 2 + dx, 3 + dy, char, 229)


def draw_houses(canvas, tick):
    scroll = tick // 2
    for left, width, height in HOUSES:
        for dx in range(width):
            x = (left + dx - scroll + 10) % STREET_LENGTH - 10
            top = GROUND - height
            for y in range(top, GROUND):
                put(canvas, x, y, " ", WHITE, FAR)
            put(canvas, x, top - 1, "▄", 189)
            # Windows stay above the toys' heads.
            if dx % 3 == 1:
                for y in range(top + 1, 8, 2):
                    put(canvas, x, y, "▪", GOLD if (left + y + dx) % 4 else 240)


def draw_garland(canvas, tick):
    for x in range(WIDTH):
        sag = 1 if 4 <= x % 12 <= 8 else 0
        put(canvas, x, sag, "─", 29)
        if x % 4 == 2:
            lit = (RED, GOLD, BLUE, PINK)[(x // 4 + tick // 4) % 4]
            put(canvas, x, sag + 1, "●", lit)


def draw_road(canvas, tick):
    for x in range(WIDTH):
        put(canvas, x, GROUND, "▀", SNOW, ROAD)
        stone = "▂▂▂   "[(x + tick) % 6]
        put(canvas, x, GROUND + 1, stone, 242, ROAD)


def draw_sprite(canvas, left, top, rows):
    for dy, (art, colours) in enumerate(rows):
        start = len(art) - len(art.lstrip())
        for dx in range(start, len(art.rstrip())):  # solid between its edges
            put(canvas, left + dx, top + dy, art[dx],
                KEY.get(colours[dx], WHITE))


def draw_parade(canvas, tick):
    beat = tick // 3
    for place, (left, poses) in enumerate(PARADE):
        rows = poses[(beat + place) % 2 if poses is not RABBIT else beat % 2]
        hop = (beat + place) % 2 if poses is not RABBIT else 0
        draw_sprite(canvas, left, GROUND - len(rows) - hop, rows)


def draw_music(canvas, tick):
    """Notes rise from the drum and drift back over the parade."""
    for i in range(4):
        age = (tick + i * 5) % 20
        x = 49 - age - i % 2
        y = 7 - age // 4
        put(canvas, x, y, "♪♫"[i % 2], (GOLD, PINK, GREEN, BLUE)[i])
    if tick // 3 % 2 == 0:
        for dx, char in enumerate("boom!"):
            put(canvas, 53 + dx, 6, char, ORANGE)


def frame(tick):
    canvas = blank()
    draw_sky(canvas, tick)
    draw_houses(canvas, tick)  # over the far snowflakes
    for draw in (draw_garland, draw_road, draw_music, draw_parade):
        draw(canvas, tick)
    return canvas


def render(canvas):
    """Turn a canvas into lines of text with ANSI colours."""
    lines = []
    for row in canvas:
        parts, last = [], None
        for char, fg, bg in row:
            if (fg, bg) != last:
                parts.append(f"\x1b[38;5;{fg};48;5;{bg}m")
                last = (fg, bg)
            parts.append(char)
        lines.append("".join(parts) + "\x1b[0m")
    return "\n".join(lines)


def animate(out, pause=0.1):
    tick = 0
    try:
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        while True:
            out.write("\x1b[H" + render(frame(tick)))
            out.flush()
            tick += 1
            time.sleep(pause)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        out.flush()


def main(args):
    if "--once" in args:
        print(render(frame(0)))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main(sys.argv[1:])
