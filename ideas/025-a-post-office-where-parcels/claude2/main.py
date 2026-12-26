"""The Little Post Office: sort parcels as they ride the conveyor belt."""

import argparse
import random
import select
import shutil
import signal
import sys
import time

try:
    import termios
    import tty
except ImportError:  # no keyboard control here; the helper still sorts
    termios = tty = None

W, H = 60, 18
TICK = 0.14

RESET = "\x1b[0m"


def colour(code):
    return "\x1b[38;5;%dm" % code


RED, GREEN, BLUE = colour(203), colour(114), colour(75)
GOLD, WHITE, GREY = colour(221), colour(255), colour(245)
DARK, WOOD, PAPER = colour(239), colour(137), colour(180)
NIGHT, PINE = colour(67), colour(71)

# Each kind has its own shape as well as its own colour.
KINDS = (("★", RED, "STAR"), ("♥", GREEN, "HEART"), ("♦", BLUE, "GEM"))
BINS = (14, 28, 42)  # centre column of each chute
PARCEL_W = 7
BELT_END = 51        # a parcel whose left edge gets here drops off the end
PARCEL_TOP = 5
FALL_STEPS = 6
GAP = 12             # columns between new parcels
IDLE_TICKS = 70      # about ten seconds without a key and the helper returns


class Parcel:
    def __init__(self, kind, x=1):
        self.kind = kind
        self.x = x
        self.fall = 0      # 0 means still riding the belt
        self.chute = None

    @property
    def centre(self):
        return self.x + PARCEL_W // 2


class World:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.parcels = []
        self.ticks = 0
        self.counts = [0, 0, 0]
        self.missed = 0
        self.streak = 0
        self.message = "Welcome! Parcels are on the way."
        self.mood = 0      # ticks left: positive happy, negative puzzled
        self.idle = IDLE_TICKS
        self.spawn()

    @property
    def auto(self):
        return self.idle >= IDLE_TICKS

    def spawn(self):
        self.parcels.append(Parcel(self.rng.randrange(len(KINDS))))

    def under(self, chute):
        """The parcel close enough to a chute to be pushed, or None."""
        near = [p for p in self.parcels
                if not p.fall and abs(p.centre - BINS[chute]) <= 3]
        return min(near, key=lambda p: abs(p.centre - BINS[chute]), default=None)

    def push(self, chute):
        """Send the parcel at a chute down it. True if it belonged there."""
        parcel = self.under(chute)
        if parcel is None:
            self.message = "Nothing at chute %d yet." % (chute + 1)
            return False
        if parcel.kind != chute:
            symbol, _, name = KINDS[parcel.kind]
            self.message = "Oops! %s %s goes down chute %d." % (
                symbol, name, parcel.kind + 1)
            self.streak = 0
            self.mood = -10
            return False
        parcel.fall = 1
        parcel.chute = chute
        parcel.x = BINS[chute] - PARCEL_W // 2
        return True

    def key(self, char):
        if char in ("1", "2", "3"):
            if self.auto:
                self.streak = 0
                self.message = "You're sorting now!"
            self.idle = 0
            self.push(int(char) - 1)

    def step(self):
        self.ticks += 1
        self.idle += 1
        if self.mood:
            self.mood -= 1 if self.mood > 0 else -1
        for p in list(self.parcels):
            if p.fall:
                p.fall += 1
                if p.fall > FALL_STEPS:
                    self.parcels.remove(p)
                    self.counts[p.chute] += 1
                    self.streak += 1
                    self.mood = 8
                    self.message = "%s delivered!  %d in a row." % (
                        KINDS[p.chute][0], self.streak)
                continue
            p.x += 1
            if p.x >= BELT_END:
                self.parcels.remove(p)
                self.missed += 1
                self.streak = 0
                self.mood = -8
                self.message = "One rode to the end. Into the cart!"
        if self.auto:
            for p in self.parcels:
                if not p.fall and p.centre == BINS[p.kind]:
                    self.push(p.kind)
        newest = min((p.x for p in self.parcels if not p.fall), default=W)
        if newest > GAP and self.rng.random() < 0.3:
            self.spawn()


class Canvas:
    def __init__(self):
        self.cells = [[(" ", "")] * W for _ in range(H)]

    def put(self, x, y, text, col=""):
        for i, ch in enumerate(text):
            if 0 <= x + i < W and 0 <= y < H:
                self.cells[y][x + i] = (ch, col)

    def lines(self, ansi=True):
        out = []
        for row in self.cells:
            line, last = [], ""
            for ch, col in row:
                if ansi and col != last:
                    line.append(RESET + col if col else RESET)
                    last = col
                line.append(ch)
            if last:
                line.append(RESET)
            out.append("".join(line))
        return out


def draw_window(c, x, ticks):
    c.put(x, 1, "╭─────┬─────╮", WOOD)
    for y in (2, 3):
        c.put(x, y, "│     │     │", WOOD)
    c.put(x, 4, "╰─────┴─────╯", WOOD)
    for i, col in enumerate((1, 3, 5, 7, 9, 11)):
        row = (ticks // 4 + (i * 3 + x) // 2) % 2
        c.put(x + col, 2 + row, "*" if i % 3 == 0 else "·",
              WHITE if i % 2 == 0 else NIGHT)


def draw_room(c, world):
    title = " THE LITTLE POST OFFICE "
    c.put(0, 0, "═" * W, WOOD)
    c.put((W - len(title)) // 2, 0, title, GOLD)
    draw_window(c, 4, world.ticks)
    draw_window(c, 36, world.ticks + 5)
    # garland with twinkling lights
    for i in range(17):
        bulb = (i + world.ticks // 3) % 3
        c.put(18 + i, 1, "●" if i % 3 == 1 else "~",
              KINDS[bulb][1] if i % 3 == 1 else PINE)
    c.put(20, 2, "┌───────────┐", GREY)
    c.put(20, 3, "│           │", GREY)
    c.put(20, 4, "└───────────┘", GREY)
    c.put(22, 3, "✉ POST ✉", GOLD)
    # the clerk
    face = "(^.^)" if world.mood > 0 else "(o.O)" if world.mood < 0 else "(o.o)"
    if not world.mood and world.ticks % 30 < 2:
        face = "(-.-)"
    c.put(52, 2, "▄███▄", BLUE)
    c.put(52, 3, face, PAPER)
    c.put(51, 4, "/|▒▒▒|\\", BLUE)


def draw_belt(c, world):
    c.put(0, 8, "▀" * BELT_END, GREY)
    phase = world.ticks % 4
    c.put(0, 9, "".join("◎" if (x - phase) % 4 == 0 else "─"
                        for x in range(BELT_END)), DARK)
    for x in (1, 21, 35, 49):
        c.put(x, 10, "┃", DARK)
    for y, part in enumerate(("▐█▌", "▐ ▌", "▐ ▌")):
        c.put(0, PARCEL_TOP + y, part, WOOD)


def draw_parcel(c, p):
    symbol, col, _ = KINDS[p.kind]
    y = PARCEL_TOP + p.fall
    c.put(p.x, y, "┏━━┳━━┓", col)
    c.put(p.x, y + 1, "┃     ┃", col)
    c.put(p.x + 3, y + 1, symbol, col)
    c.put(p.x, y + 2, "┗━━┻━━┛", col)


def draw_bins(c, world):
    for i, (centre, (symbol, col, name)) in enumerate(zip(BINS, KINDS)):
        left = centre - 5
        ready = world.under(i) is not None
        button = "▼[%d]▼" if ready else " [%d] "
        c.put(centre - 2, 10, button % (i + 1), WHITE if ready else col)
        for y in (11, 12, 13):
            c.put(left, y, "║", col)
            c.put(left + 10, y, "║", col)
        c.put(left, 14, "╚" + "═" * 9 + "╝", col)
        # stamped letters pile up inside
        pile = min(world.counts[i], 14)
        c.put(left + 2, 12, "✉" * max(0, pile - 7), PAPER)
        c.put(left + 2, 13, "✉" * min(pile, 7), PAPER)
        label = "%s %s %d" % (symbol, name, world.counts[i])
        c.put(centre - len(label) // 2, 15, label, col)
    c.put(51, 11, "╲     ╱", WOOD)
    c.put(52, 12, "╲▁▁▁╱", WOOD)
    c.put(52, 13, " ◎ ◎", GREY)
    c.put(52, 12, "╲", WOOD)
    c.put(53, 12, str(world.missed).center(3), WHITE)
    c.put(56, 12, "╱", WOOD)
    c.put(52, 15, "CART", WOOD)


def render(world):
    c = Canvas()
    draw_room(c, world)
    draw_belt(c, world)
    draw_bins(c, world)
    for p in world.parcels:
        draw_parcel(c, p)
    c.put(0, 16, "─" * W, DARK)
    sent = "Sent %d" % sum(world.counts)
    c.put(1, 16, " %s " % sent, GOLD)
    mode = " helper sorting " if world.auto else " you're sorting "
    c.put(W - len(mode) - 1, 16, mode, GREEN if not world.auto else GREY)
    c.put(1, 17, world.message[:37], WHITE)
    c.put(39, 17, "keys 1 2 3 · q quits", GREY)
    return c


def picture():
    """A finished scene: some mail sorted and a parcel on its way down."""
    world = World(seed=25)
    for _ in range(600):
        world.step()
    # carry on until the belt is busy and one parcel is mid-drop
    for _ in range(2000):
        riding = sum(not p.fall for p in world.parcels)
        if riding >= 3 and any(p.fall == 3 for p in world.parcels):
            break
        world.step()
    return render(world)


def read_keys(fd, wait):
    """Wait up to `wait` seconds and return whatever was typed."""
    if fd is None:
        time.sleep(wait)
        return ""
    if not select.select([fd], [], [], wait)[0]:
        return ""
    with open(fd, "rb", buffering=0, closefd=False) as keyboard:
        return (keyboard.read(32) or b"").decode("ascii", "ignore")


def play():
    signal.signal(signal.SIGINT, signal.default_int_handler)
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    out = sys.stdout
    fd = saved = None
    if termios and sys.stdin.isatty():
        fd = sys.stdin.fileno()
        saved = termios.tcgetattr(fd)
    world = World()
    try:
        if saved:
            tty.setcbreak(fd)
        out.write("\x1b[?1049h\x1b[?25l\x1b[2J")
        due = time.monotonic() + TICK
        size = None
        while True:
            now_size = shutil.get_terminal_size((W, H))
            if now_size != size:
                size = now_size
                out.write("\x1b[2J")
            if size.columns < W or size.lines < H:
                out.write("\x1b[HPlease make the window 60 x 18."[:size.columns + 3])
            else:
                for y, line in enumerate(render(world).lines()):
                    out.write("\x1b[%d;1H%s" % (y + 1, line))
            out.flush()
            while (left := due - time.monotonic()) > 0:
                typed = read_keys(fd, left)
                if "q" in typed.lower():
                    return
                for char in typed:
                    world.key(char)
            world.step()
            due = max(due + TICK, time.monotonic())
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        out.write(RESET + "\x1b[?25h\x1b[?1049l")
        out.flush()
        if saved:
            termios.tcsetattr(fd, termios.TCSADRAIN, saved)
    print("The post office is closed. Thanks for sorting!")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--once", action="store_true",
                        help="print one picture and end")
    if parser.parse_args(argv).once:
        print("\n".join(picture().lines()))
    else:
        play()


if __name__ == "__main__":
    main()
