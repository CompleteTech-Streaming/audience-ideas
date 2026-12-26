"""A snow globe that gets shaken and slowly settles.

Each character cell holds two square-ish pixels, drawn with half blocks.
"""
import math
import random
import select
import sys
import time

COLS, ROWS = 60, 18
W, H = COLS, ROWS * 2
CX, CY, R = 29.5, 15.0, 15.5
FLAKES = 120
SHAKE_TIME = 1.6      # seconds of hard shaking
CYCLE = 22.0          # seconds until the globe shakes itself again
PILE_STEP = 0.25      # pile height added by one resting flake
PILE_MAX = 4.0

SNOW = (255, 255, 255)
SNOW_SHADE = (200, 216, 240)


def inside(x, y, margin=0.0):
    return math.hypot(x - CX, y - CY) <= R - margin


def ground(x):
    """Top of the snowy hill inside the globe, before any flakes land."""
    return 24.5 + ((x - CX) / 11.0) ** 2 * 1.2 + 0.5 * math.sin(x * 0.55)


class Globe:
    def __init__(self, seed=4):
        self.rng = random.Random(seed)
        self.time = 0.0
        self.since_shake = 0.0
        self.pile = [0.0] * W
        self.flakes = []
        while len(self.flakes) < FLAKES:
            x = self.rng.uniform(CX - R, CX + R)
            y = self.rng.uniform(CY - R, ground(x) - 1)
            if inside(x, y, 1):
                self.flakes.append(self._flake(x, y))

    def _flake(self, x, y):
        return {"x": x, "y": y, "vx": 0.0, "vy": 0.0, "rest": False,
                "fall": self.rng.uniform(1.6, 3.6),
                "phase": self.rng.uniform(0, math.tau),
                "bright": self.rng.random() < 0.6}

    def shake(self):
        self.since_shake = 0.0
        self.pile = [0.0] * W
        for f in self.flakes:
            f["rest"] = False
            f["vx"] = self.rng.uniform(-22, 22)
            f["vy"] = self.rng.uniform(-26, 4)

    @property
    def energy(self):
        """How stirred up the water is: 1 while shaking, then fading to 0."""
        return math.exp(-max(0.0, self.since_shake - SHAKE_TIME) / 2.6)

    def offset(self):
        """Sideways jiggle of the whole globe, in columns."""
        if self.since_shake >= SHAKE_TIME:
            return 0
        return round(2.4 * math.sin(self.since_shake * 22))

    def floor(self, x):
        col = min(W - 1, max(0, int(round(x))))
        return ground(col) - self.pile[col]

    def step(self, dt):
        self.time += dt
        self.since_shake += dt
        e = self.energy
        ease = min(1.0, 3.0 * dt)
        for f in self.flakes:
            if f["rest"]:
                continue
            dx, dy = f["x"] - CX, f["y"] - CY
            # The water swirls around the middle and drifts gently sideways.
            swirl = 2.4 * e * max(0.0, 1 - (dx * dx + dy * dy) / (R * R))
            flow_x = -dy * swirl - dx * 0.15 * e + 1.3 * math.sin(self.time * 1.3 + f["phase"])
            flow_y = dx * swirl - dy * 0.15 * e + f["fall"] * (1 - 0.6 * e)
            f["vx"] += (flow_x - f["vx"]) * ease + self.rng.uniform(-60, 60) * e * dt
            f["vy"] += (flow_y - f["vy"]) * ease + self.rng.uniform(-60, 60) * e * dt
            f["x"] += f["vx"] * dt
            f["y"] += f["vy"] * dt
            dist = math.hypot(f["x"] - CX, f["y"] - CY)
            if dist > R - 1.2:
                pull = (R - 1.2) / dist
                f["x"] = CX + (f["x"] - CX) * pull
                f["y"] = CY + (f["y"] - CY) * pull
                f["vx"] *= 0.5
                f["vy"] *= 0.5
            if f["y"] >= self.floor(f["x"]):
                if e < 0.5:
                    self._land(f)
                else:
                    f["y"] = self.floor(f["x"])
                    f["vy"] = -abs(f["vy"])

    def _land(self, f):
        col = min(W - 1, max(0, int(round(f["x"]))))
        # Roll down to a lower neighbour so the drifts stay smooth.
        for near in (col - 1, col + 1):
            if 0 <= near < W and self.pile[near] + 0.6 < self.pile[col]:
                if inside(near, ground(near) - self.pile[near], 1):
                    col = near
        f["rest"] = True
        f["x"], f["y"] = float(col), ground(col) - self.pile[col]
        self.pile[col] = min(PILE_MAX, self.pile[col] + PILE_STEP)


def mix(a, b, t):
    t = min(1.0, max(0.0, t))
    return tuple(round(p + (q - p) * t) for p, q in zip(a, b))


def scenery():
    """The pixels that never move: sky, hill, trees, cottage and snowman."""
    art = {}

    def put(x, y, colour):
        if inside(x, y, 0.5):
            art[(x, y)] = colour

    def rect(x0, y0, x1, y1, colour):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                put(x, y, colour)

    for y in range(H):
        for x in range(W):
            put(x, y, mix((10, 16, 52), (52, 82, 150), y / 26))

    # Crescent moon
    for y in range(3, 10):
        for x in range(34, 42):
            if math.hypot(x - 37.5, y - 6) <= 2.6 and math.hypot(x - 39, y - 5.2) > 2.2:
                put(x, y, (255, 236, 160))

    def tree(x, top, tiers):
        y = top
        for tier in range(tiers):
            for i in range(3):
                half = min(tier + i, 4)
                for dx in range(-half, half + 1):
                    shade = (38, 140, 82) if dx <= 0 else (24, 104, 66)
                    put(x + dx, y, shade)
                if i == 2:
                    put(x - half, y, SNOW_SHADE)
                    put(x + half, y, SNOW_SHADE)
                y += 1
        rect(x, y, x, y + 2, (110, 72, 44))
        put(x, top - 1, (255, 214, 64))

    tree(40, 11, 2)
    tree(19, 13, 3)

    # Cottage: chimney, walls, snowy roof, door and warm windows
    rect(31, 15, 32, 18, (130, 66, 60))
    rect(31, 14, 32, 14, SNOW)
    rect(23, 20, 33, 26, (176, 104, 66))
    for i, y in enumerate(range(15, 20)):
        rect(27 - i - 1, y, 29 + i + 1, y, (196, 50, 62))
        put(27 - i - 1, y, SNOW)
        put(29 + i + 1, y, SNOW)
    rect(27, 14, 29, 14, SNOW)
    rect(24, 21, 25, 22, (255, 214, 96))
    rect(31, 21, 32, 22, (255, 214, 96))
    rect(27, 22, 29, 26, (92, 54, 36))
    put(29, 24, (255, 214, 64))

    # Snowman with a top hat, carrot nose and red scarf
    rect(36, 21, 40, 23, SNOW)
    rect(37, 24, 39, 24, SNOW)
    rect(37, 18, 39, 19, SNOW)
    rect(37, 16, 39, 17, (44, 40, 58))
    rect(36, 17, 40, 17, (44, 40, 58))
    put(37, 18, (30, 30, 40))
    put(39, 18, (30, 30, 40))
    put(38, 19, (255, 140, 30))
    rect(37, 20, 39, 20, (222, 52, 60))
    put(39, 21, (222, 52, 60))
    put(38, 22, (30, 30, 40))
    # A blue shadow keeps him clear of the drifts
    for x, y in ((40, 21), (40, 22), (40, 23), (39, 24), (39, 19)):
        put(x, y, (170, 190, 228))

    for x in range(W):
        top = math.ceil(ground(x))
        for y in range(top, H):
            put(x, y, mix((236, 244, 255), (150, 176, 220), (y - top) / 5))
    return art


ART = scenery()


def pixels(globe):
    """All coloured pixels of one picture, as {(x, y): (r, g, b)}."""
    px = dict(ART)

    for x in range(W):
        for y in range(math.floor(ground(x) - globe.pile[x] + 0.5), math.ceil(ground(x))):
            if inside(x, y, 0.5):
                px[(x, y)] = SNOW

    for f in globe.flakes:
        if not f["rest"]:
            spot = (round(f["x"]), round(f["y"]))
            if inside(*spot, 0.5):
                px[spot] = SNOW if f["bright"] else SNOW_SHADE

    # Glass: a pale rim and a curved shine
    for y in range(H):
        for x in range(W):
            d = math.hypot(x - CX, y - CY)
            if R - 0.8 < d <= R + 0.4:
                light = 0.5 - ((x - CX) + (y - CY)) / (R * 2.8)
                px[(x, y)] = mix((70, 110, 170), (225, 244, 255), light)
            elif R - 3.4 < d <= R - 2.4 and x - CX < -5 and y - CY < -4:
                px[(x, y)] = mix(px[(x, y)], SNOW, 0.6)

    # Wooden base with a gold trim
    for y in range(28, H):
        half = 13 + (y - 28) * 0.8
        for x in range(W):
            if abs(x - CX) <= half:
                if y in (28, 29):
                    colour = mix((255, 220, 110), (170, 118, 40), abs(x - CX) / half)
                else:
                    colour = mix((150, 84, 46), (70, 36, 24), abs(x - CX) / half)
                px[(x, y)] = colour
    return px


def label(globe):
    if globe.since_shake < SHAKE_TIME:
        return " shake shake! "
    if globe.energy > 0.15:
        return " let it snow "
    return " all is calm "


def render(globe):
    """The picture as ROWS strings with 24-bit ANSI colours."""
    px = pixels(globe)
    shift = globe.offset()
    text = label(globe)
    start = (COLS - len(text)) // 2
    lines = []
    for row in range(ROWS):
        out = []
        for col in range(COLS):
            x = col - shift
            top, low = px.get((x, row * 2)), px.get((x, row * 2 + 1))
            if row == 16 and 0 <= x - start < len(text):
                style, char = ((255, 226, 140), (62, 32, 22)), text[x - start]
            elif top and low:
                style, char = (top, low), "▀"
            elif top:
                style, char = (top, None), "▀"
            elif low:
                style, char = (low, None), "▄"
            else:
                style, char = (None, None), " "
            fg, bg = style
            code = "0"
            if fg:
                code += ";38;2;%d;%d;%d" % fg
            if bg:
                code += ";48;2;%d;%d;%d" % bg
            out.append("\x1b[%sm%s" % (code, char))
        lines.append("".join(out) + "\x1b[0m")
    return lines


def picture():
    """A finished still: shaken, then part of the way through settling."""
    globe = Globe()
    globe.shake()
    for _ in range(110):
        globe.step(0.05)
    return "\n".join(render(globe))


def animate(out=sys.stdout):
    """Run until Ctrl+C. Space shakes the globe, q also quits."""
    old = None
    try:
        if sys.stdin.isatty():
            import termios
            import tty
            old = termios.tcgetattr(sys.stdin)
            tty.setcbreak(sys.stdin)
        out.write("\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[2J")
        globe = Globe()
        globe.since_shake = CYCLE - 1.5   # a calm moment, then the first shake
        for f in globe.flakes:
            f["y"] = min(f["y"], globe.floor(f["x"]))
        last = time.monotonic()
        while True:
            now = time.monotonic()
            globe.step(min(0.1, now - last))
            last = now
            if globe.since_shake >= CYCLE:
                globe.shake()
            out.write("\x1b[H" + "\n".join(render(globe)))
            out.flush()
            if old is None:
                time.sleep(0.05)
            elif select.select([sys.stdin], [], [], 0.05)[0]:
                key = sys.stdin.read(1)
                if key == "q":
                    break
                if key == " ":
                    globe.shake()
    except KeyboardInterrupt:
        pass
    finally:
        out.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
        out.flush()
        if old is not None:
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old)


if __name__ == "__main__":
    if "--once" in sys.argv[1:]:
        print(picture())
    else:
        animate()
