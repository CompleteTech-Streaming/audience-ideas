"""A snowplough clears a road while more snow keeps falling."""
import random
import sys
import time

WIDTH, HEIGHT = 60, 18
ROAD_TOP = 13                      # first row of tarmac; snow piles above it
MAX_SNOW = 4                       # deepest snow, in rows
PLOUGH_W, PLOUGH_H = 14, 4
PLOUGH_ROW = ROAD_TOP - PLOUGH_H   # top row of the plough sprite
PLOUGH_EVERY = 2                   # frames per column the plough moves
FLAKES = 24
FPS = 10
WARMUP_FRAMES = 90                 # --once starts this far into the show

RESET = "\x1b[0m"
HIDE_CURSOR, SHOW_CURSOR = "\x1b[?25l", "\x1b[?25h"
HOME, CLEAR = "\x1b[H", "\x1b[2J"

SKY_TOP, SKY_BOTTOM = (14, 20, 44), (58, 80, 118)
SNOW = (246, 249, 255)
SNOW_SHADE = (198, 214, 234)
TARMAC, TARMAC_DARK = (62, 64, 74), (50, 52, 62)
LINE = (250, 212, 86)
FLAKE = (236, 243, 255)
PINE, PINE_DARK = (40, 110, 80), (24, 70, 52)
TITLE = (170, 200, 240)
SPRAY = (230, 240, 255)

# The plough, facing right. Letters are looked up in PLOUGH_CELLS.
PLOUGH = (
    "    cccc      ",
    "  ccgggcc  s  ",
    "yyyyyyyyyyyyss",
    "  whww  whww  ",
)
PLOUGH_CELLS = {
    "c": ("\u2588", (206, 62, 48)),     # cab
    "g": ("\u2580", (160, 210, 240)),   # cab window
    "y": ("\u2588", (250, 176, 44)),    # body
    "s": ("\u2588", (176, 186, 200)),   # steel blade
    "w": ("\u2593", (30, 30, 36)),      # wheel
    "h": ("\u2591", (150, 150, 160)),   # hub
}

# Pine trees behind the road: (column, height in rows).
TREES = ((2, 4), (7, 3), (12, 5), (46, 4), (51, 5), (56, 3), (58, 4))
HORIZON = ROAD_TOP - MAX_SNOW - 1   # trees stand above the deepest snow


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


class Scene:
    def __init__(self, seed=46):
        self.rng = random.Random(seed)
        self.frame = 0
        self.snow = [2] * WIDTH                # snow depth per column
        self.plough_x = -PLOUGH_W              # left edge of the plough
        self.flakes = [self._new_flake(scatter=True) for _ in range(FLAKES)]

    # ----- simulation -------------------------------------------------

    def step(self):
        self.frame += 1
        if self.frame % PLOUGH_EVERY == 0:
            self.plough_x += 1
        if self.plough_x >= WIDTH + 2:         # back to the start of the road
            self.plough_x = -PLOUGH_W
            self.snow = [2] * WIDTH
        self._clear_under_plough()
        self._pile_bank()
        self._fall_snow()

    def _clear_under_plough(self):
        for x in self._columns(self.plough_x, PLOUGH_W):
            self.snow[x] = 0

    def _pile_bank(self):
        # Snow the blade shoves forward builds up just ahead of it.
        if self.frame % 3:
            return
        for x in self._columns(self.plough_x + PLOUGH_W, 3):
            self.snow[x] = min(MAX_SNOW, self.snow[x] + 1)

    def _fall_snow(self):
        for i, flake in enumerate(self.flakes):
            flake[1] += flake[2]
            flake[0] = min(WIDTH - 1, max(0.0, flake[0] + flake[3]))
            column = int(flake[0])
            if flake[1] >= ROAD_TOP - self.snow[column] - 1:
                if self.snow[column] < MAX_SNOW:
                    self.snow[column] += 1
                self.flakes[i] = self._new_flake()

    def _new_flake(self, scatter=False):
        y = self.rng.uniform(0, ROAD_TOP) if scatter else self.rng.uniform(-6, 0)
        speed = self.rng.uniform(0.25, 0.55)
        drift = self.rng.uniform(-0.12, 0.12)
        return [self.rng.uniform(0, WIDTH - 1), y, speed, drift]

    @staticmethod
    def _columns(start, width):
        return [x for x in range(start, start + width) if 0 <= x < WIDTH]

    # ----- drawing ----------------------------------------------------

    def cells(self):
        """A grid of (character, foreground, background) per screen cell."""
        grid = [[(" ", None, None) for _ in range(WIDTH)] for _ in range(HEIGHT)]

        def put(x, y, ch, fg=None, bg=None):
            if 0 <= x < WIDTH and 0 <= y < HEIGHT:
                old_ch, old_fg, old_bg = grid[y][x]
                grid[y][x] = (ch, fg if fg is not None else old_fg,
                              bg if bg is not None else old_bg)

        for y in range(HEIGHT):
            sky = mix(SKY_TOP, SKY_BOTTOM, min(y, ROAD_TOP) / ROAD_TOP)
            for x in range(WIDTH):
                put(x, y, " ", bg=sky)

        for column, height in TREES:
            for k in range(height):
                half = k // 2
                shade = PINE if k < height - 1 else PINE_DARK
                for dx in range(-half, half + 1):
                    put(column + dx, HORIZON - k, "\u2593", shade)
            put(column, HORIZON - height, "\u25b2", PINE)

        for x in range(WIDTH):
            for k in range(self.snow[x]):
                put(x, ROAD_TOP - 1 - k, "\u2588",
                    SNOW if k == self.snow[x] - 1 else SNOW_SHADE)

        for y in range(ROAD_TOP, HEIGHT):
            for x in range(WIDTH):
                put(x, y, " ", bg=TARMAC if y % 2 else TARMAC_DARK)
        scroll = self.frame // PLOUGH_EVERY
        for x in range(WIDTH):
            if (x + scroll) % 8 < 4:
                put(x, ROAD_TOP + 2, "\u2584", LINE, TARMAC)

        for flake in self.flakes:
            y = int(flake[1])
            if 0 <= y < HEIGHT:
                put(int(flake[0]), y, "*" if flake[2] > 0.4 else "\u00b7", FLAKE)

        self._draw_plough(put)
        self._draw_title(put)
        return grid

    def _draw_title(self, put):
        text = "* Snow keeps falling *"
        start = (WIDTH - len(text)) // 2
        for i, ch in enumerate(text):
            put(start + i, 0, ch, TITLE)

    def _draw_plough(self, put):
        for row, line in enumerate(PLOUGH):
            for col, code in enumerate(line):
                if code in PLOUGH_CELLS:
                    ch, fg = PLOUGH_CELLS[code]
                    put(self.plough_x + col, PLOUGH_ROW + row, ch, fg)
        # Spray thrown up in front of the blade.
        for k in range(3):
            if (self.frame + k) % 2 == 0:
                put(self.plough_x + PLOUGH_W + k,
                    PLOUGH_ROW + 2 - (self.frame + k) % 3, "\u00b7", SPRAY)

    def lines(self):
        """The current picture as text lines with ANSI colour codes."""
        out = []
        for row in self.cells():
            parts = []
            current = None
            for ch, fg, bg in row:
                if (fg, bg) != current:
                    parts.append(_sgr(fg, bg))
                    current = (fg, bg)
                parts.append(ch)
            parts.append(RESET)
            out.append("".join(parts))
        return out


def _sgr(fg, bg):
    codes = []
    codes.append("38;2;%d;%d;%d" % fg if fg else "39")
    codes.append("48;2;%d;%d;%d" % bg if bg else "49")
    return "\x1b[" + ";".join(codes) + "m"


def picture():
    """One finished picture, a little way into the show."""
    scene = Scene()
    for _ in range(WARMUP_FRAMES):
        scene.step()
    return scene.lines()


def animate(out, frames=None, sleep=time.sleep):
    """Draw the show until Ctrl+C, or for `frames` frames."""
    scene = Scene()
    out.write(HIDE_CURSOR + CLEAR)
    try:
        shown = 0
        while frames is None or shown < frames:
            out.write(HOME + "\n".join(scene.lines()))
            out.flush()
            scene.step()
            shown += 1
            sleep(1 / FPS)
    finally:
        out.write(RESET + SHOW_CURSOR + "\n")
        out.flush()


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if "--once" in args:
        sys.stdout.write("\n".join(picture()) + RESET + "\n")
        return 0
    try:
        animate(sys.stdout)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
