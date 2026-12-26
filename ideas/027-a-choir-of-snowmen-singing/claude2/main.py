"""A choir of snowmen singing under a streetlamp."""
import random
import sys
import time

WIDTH, HEIGHT = 60, 18
FPS = 10
BEAT = 0.34  # seconds
ONCE_TIME = 9 * BEAT + 0.1

# "Jingle Bells" (1857, public domain): (word to show, beats)
SONG = [
    [("Jin", 1), ("gle ", 1), ("bells, ", 2), ("jin", 1), ("gle ", 1), ("bells,", 2)],
    [("jin", 1), ("gle ", 1), ("all ", 1.5), ("the ", .5), ("way!", 4)],
    [("Oh, ", 1), ("what ", 1), ("fun ", 1.5), ("it ", .5), ("is ", 1), ("to ", 1), ("ride", 2)],
    [("in ", 1), ("a ", 1), ("one-", 1), ("horse ", 1), ("o", 1), ("pen ", 1), ("sleigh!", 2)],
]
SONG_BEATS = sum(beats for line in SONG for _, beats in line)

NIGHT, LIGHT = 17, (58, 59)
SNOW_WHITE, COAL, GOLD, ORANGE, METAL = 255, 16, 220, 202, 250
SCARVES = [196, 34, 201, 39, 214]
HATS = [160, 28, 97, 31, 130]
LEFTS = [7, 17, 27, 37, 47]
LAMP_X = 31

# "#" is solid snow; other block characters are the snow's rounded edges.
MOUTH_ROW = 3
HEAD = [2, 3]  # rows of the face, below the hat
BODY = ["  #####  ",   # face: eyes
        "  #####  ",   # face: mouth
        "  #####  ",   # scarf
        " ▟#####▙ ",
        "▐#######▌"]
TWIG = 137


def song_position(t):
    """Return (line number, syllable number, fraction through the note)."""
    beat = (t / BEAT) % SONG_BEATS
    for i, line in enumerate(SONG):
        for j, (_, beats) in enumerate(line):
            if beat < beats:
                return i, j, beat / beats
            beat -= beats
    return 0, 0, 0.0  # floating point landed exactly on the end


def put(grid, x, y, char, fg, bg=None):
    """Draw one character, ignoring anything off the picture."""
    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        grid[y][x] = (char, fg, grid[y][x][2] if bg is None else bg)


def text(grid, x, y, string, fg, bg=None):
    for i, char in enumerate(string):
        put(grid, x + i, y, char, fg, bg)


def draw_sky(grid, t):
    rng = random.Random(7)
    for _ in range(28):
        x, y = rng.randrange(WIDTH), rng.randrange(7)
        twinkle = (int(t * 2) + x) % 5 == 0
        put(grid, x, y, "+" if twinkle else "·", GOLD if twinkle else 110)
    text(grid, 51, 0, "▄██▄", 230)
    text(grid, 50, 1, "███▀", 230)
    text(grid, 51, 2, "▀██▀", 230)


def draw_light(grid):
    """A warm cone that widens from the lantern down to the snow."""
    for y in range(5, 15):
        half = 3 + (y - 5) * 3
        for x in range(LAMP_X - half, LAMP_X + half + 1):
            edge = abs(x - LAMP_X) > half - 3
            put(grid, x, y, " ", SNOW_WHITE, LIGHT[0] if edge else LIGHT[1])


def draw_snow(grid, t):
    rng = random.Random(3)
    for _ in range(38):
        x0, y0 = rng.randrange(WIDTH), rng.randrange(15)
        speed = rng.uniform(1.0, 2.5)
        y = int(y0 + t * speed) % 15
        x = (x0 + int(t * 0.7 + y0) % 3 - 1) % WIDTH
        put(grid, x, y, rng.choice("··*"), 195)


def draw_lamp(grid):
    for y in range(2, 15):
        put(grid, 3, y, "┃", METAL)
    text(grid, 3, 1, "┏" + "━" * (LAMP_X - 4) + "┓", METAL)
    text(grid, 4, 2, "╱", METAL)
    text(grid, LAMP_X - 2, 2, "▄███▄", METAL)
    text(grid, LAMP_X - 2, 3, "▐", METAL)
    text(grid, LAMP_X - 1, 3, "░█░", 230, GOLD)
    text(grid, LAMP_X + 2, 3, "▌", METAL)
    text(grid, LAMP_X - 2, 4, "▀▀▀▀▀", GOLD)
    text(grid, 1, 15, "▗▟█▙▖", METAL)


def draw_snowman(grid, n, t):
    line, syllable, part = song_position(t)
    singing = part < 0.85
    left, top = LEFTS[n], 8
    # Heads sway and arms wave in turn with the syllables.
    beat = (syllable + n) % 2
    sway = (1 if beat else -1) if singing else 0
    for row, shape in enumerate(BODY):
        y = top + 2 + row
        shift = sway if y - top in HEAD else 0
        for i, char in enumerate(shape):
            if char == "#":
                put(grid, left + i + shift, y, " ", COAL, SNOW_WHITE)
            elif char != " ":
                put(grid, left + i + shift, y, char, SNOW_WHITE)

    head = left + sway
    text(grid, head + 3, top, "▄▄▄", HATS[n])
    text(grid, head + 2, top + 1, "▀▀▀▀▀", HATS[n])
    # Eyes close happily on long notes; the mouth follows the song.
    eye = "^" if singing and SONG[line][syllable][1] >= 2 else "•"
    put(grid, head + 3, top + 2, eye, COAL)
    put(grid, head + 4, top + 2, "▾", ORANGE)
    put(grid, head + 5, top + 2, eye, COAL)
    mouth = ("O" if (syllable + n) % 3 else "o") if singing else "-"
    put(grid, head + 4, top + MOUTH_ROW, mouth, 124)

    text(grid, left + 2, top + 4, "▀▀▀▀▀", SCARVES[n])
    put(grid, left + 6, top + 5, "▌", SCARVES[n])
    put(grid, left + 4, top + 5, "•", COAL)
    put(grid, left + 4, top + 6, "•", COAL)
    put(grid, left + (0 if beat else 1), top + 4 + beat, "─" if beat else "╲", TWIG)
    put(grid, left + (7 if beat else 8), top + 5 - beat, "╱" if beat else "─", TWIG)


def draw_notes(grid, t):
    for n, left in enumerate(LEFTS):
        age = (t / (BEAT * 4) + n * 0.37) % 1.0
        x = left + 4 + (1 if int(age * 6) % 2 else -1)
        put(grid, x, 7 - int(age * 3), "♪♫"[n % 2], SCARVES[n] if n != 1 else 82)


def draw_ground(grid):
    for x in range(WIDTH):
        lit = abs(x - LAMP_X) < 28
        put(grid, x, 15, "▀", 230 if lit else 189, 189 if lit else 146)
        put(grid, x, 16, " ", SNOW_WHITE, NIGHT)


def draw_lyrics(grid, t):
    line, syllable, _ = song_position(t)
    words = [word for word, _ in SONG[line]]
    x = (WIDTH - len("".join(words))) // 2
    text(grid, x - 3, 16, "♪", GOLD)
    for j, word in enumerate(words):
        text(grid, x, 16, word, GOLD if j == syllable else 231 if j < syllable else 103)
        x += len(word)
    text(grid, x + 2, 16, "♪", GOLD)


def render(t):
    """Return the picture at time t as rows of (char, foreground, background)."""
    grid = [[(" ", SNOW_WHITE, NIGHT)] * WIDTH for _ in range(HEIGHT)]
    draw_sky(grid, t)
    draw_light(grid)
    draw_snow(grid, t)
    draw_lamp(grid)
    draw_ground(grid)
    for n in range(len(LEFTS)):
        draw_snowman(grid, n, t)
    draw_notes(grid, t)
    draw_lyrics(grid, t)
    text(grid, 17, 17, "the snowman streetlamp choir", 67)
    return grid


def to_ansi(grid):
    rows = []
    for row in grid:
        out, last = [], None
        for char, fg, bg in row:
            if (fg, bg) != last:
                out.append(f"\x1b[38;5;{fg};48;5;{bg}m")
                last = (fg, bg)
            out.append(char)
        rows.append("".join(out) + "\x1b[0m")
    return "\n".join(rows)


def animate(out, sleep=time.sleep, clock=time.monotonic):
    """Play until Ctrl+C, then give the terminal back as it was."""
    start = clock()
    try:
        # other screen, hide cursor, no line wrap, clear
        out.write("\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[2J")
        while True:
            out.write("\x1b[H" + to_ansi(render(clock() - start)))
            out.flush()
            sleep(1 / FPS)
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
        out.flush()


def main(argv):
    if "--once" in argv:
        print(to_ansi(render(ONCE_TIME)))
    else:
        animate(sys.stdout)


if __name__ == "__main__":
    main(sys.argv[1:])
