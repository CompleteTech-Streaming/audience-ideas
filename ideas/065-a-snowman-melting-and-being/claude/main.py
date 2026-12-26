"""A snowman melts in the sun, then children build it again.

    python3 main.py          the endless animation (Ctrl+C ends it)
    python3 main.py --once   one finished picture
"""

import sys
import time
from dataclasses import dataclass
from typing import Iterator, Optional, Sequence, Tuple

WIDTH = 60
HEIGHT = 18
FRAME_SECONDS = 0.12

GROUND = 15.0  # the snowman's bottom edge, in rows
GROUND_ROW = 16
CAPTION_ROW = 17
MIDDLE_X = 30
FULL = (1.0, 1.0, 1.0)
NOTHING = (0.0, 0.0, 0.0)
BALL_RY = (3.0, 2.0, 2.0)  # bottom, middle, head at full size

RESET = "\x1b[0m"
HOME = "\x1b[H"
CLEAR = "\x1b[2J"
HIDE_CURSOR = "\x1b[?25l"
SHOW_CURSOR = "\x1b[?25h"

SNOW = "\x1b[97m"
SNOW_EDGE = "\x1b[37m"
FACE = "\x1b[30;107m"  # black on white: eyes, mouth, buttons
SCARF = "\x1b[31;107m"
NOSE = "\x1b[38;5;208m"
ARM = "\x1b[33m"
HAT = "\x1b[100m"  # dark grey block
PUDDLE = "\x1b[36m"
GROUND_STYLE = "\x1b[90m"
SPARK = "\x1b[93m"
FLAKE = "\x1b[97m"
CAPTION_STYLE = "\x1b[96m"
SKIN = "\x1b[93m"
PANTS = "\x1b[35m"
SHIRTS = ("\x1b[31m", "\x1b[34m")  # red, blue

SPARKLES = ((20, 4), (40, 3), (21, 11), (39, 10), (15, 7), (45, 6))

STAND = "A snowman stands in the snow."
MELT = "The sun is out... drip, drip."
EMPTY = "Only a puddle and a hat are left."
ARRIVE = "Children come with mittens and buckets!"
BUILD = "Roll, stack, and add a hat!"
CELEBRATE = "The snowman is back! Hooray!"
LEAVE = "See you next winter!"
BUILT = "Built again, by the children!"

KIDS_AT = ((18, False), (42, False))
BARE = {"hat": None, "arms": False, "face": False}


@dataclass
class Pose:
    scales: Tuple[float, float, float] = FULL  # bottom, middle, head
    hat: Optional[int] = 0  # row of the hat's crown; None hides it
    arms: bool = True
    face: bool = True  # face, scarf and buttons
    puddle: float = 0.0  # 0 to 1
    kids: Sequence[Tuple[int, bool]] = ()  # (x, hopping)
    flakes: bool = True
    sparkle: bool = False
    caption: str = ""


class Canvas:
    def __init__(self):
        self.cells = [[(" ", RESET)] * WIDTH for _ in range(HEIGHT)]

    def put(self, x, y, char, style=RESET):
        if 0 <= x < WIDTH and 0 <= y < HEIGHT:
            self.cells[y][x] = (char, style)

    def text(self, x, y, s, style=RESET):
        for i, char in enumerate(s):
            self.put(x + i, y, char, style)

    def render(self) -> str:
        lines = []
        for row in self.cells:
            parts = []
            current = None
            for char, style in row:
                if style != current:
                    parts.append(style)
                    current = style
                parts.append(char)
            parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


def ball_positions(scales):
    """Stack the three balls on the ground. Returns (centre row, radius) pairs."""
    edge = GROUND
    balls = []
    for full, scale in zip(BALL_RY, scales):
        ry = full * scale
        balls.append((edge - ry, ry))
        edge = edge - 2 * ry + 0.2 * ry  # the top of this ball, overlapping the next
    return balls


def draw_ball(canvas, cy, ry):
    if ry < 0.3:
        return
    rx = 2 * ry  # characters are about twice as tall as they are wide

    def inside(x, y):
        return ((x - MIDDLE_X) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0

    reach = int(rx) + 2
    for y in range(int(cy - ry) - 1, int(cy + ry) + 2):
        for x in range(MIDDLE_X - reach, MIDDLE_X + reach + 1):
            if not inside(x, y):
                continue
            rim = not all(inside(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            if rim:
                canvas.put(x, y, "▒", SNOW_EDGE)
            else:
                canvas.put(x, y, "█", SNOW)


def draw_face_and_clothes(canvas):
    # Head centre is row 4, middle ball row 7.6, bottom ball row 12.
    canvas.put(28, 3, "o", FACE)
    canvas.put(32, 3, "o", FACE)
    canvas.put(28, 5, "\\", FACE)
    for x in (29, 30, 31):
        canvas.put(x, 5, "_", FACE)
    canvas.put(32, 5, "/", FACE)
    canvas.put(34, 4, ">", NOSE)
    for x in range(27, 34):
        canvas.put(x, 7, "=", SCARF)
    canvas.put(32, 8, "|", SCARF)
    canvas.put(32, 9, "|", SCARF)
    canvas.put(30, 8, "o", FACE)
    canvas.put(30, 11, "o", FACE)


def draw_arms(canvas):
    canvas.put(26, 6, "\\", ARM)
    canvas.put(25, 5, "\\", ARM)
    canvas.put(34, 6, "/", ARM)
    canvas.put(35, 5, "/", ARM)


def draw_hat(canvas, drop):
    for x in range(28, 33):
        canvas.put(x, drop, " ", HAT)
    for x in range(25, 36):
        canvas.put(x, drop + 1, " ", HAT)


def draw_kid(canvas, x, top, shirt):
    canvas.put(x, top, "o", SKIN)
    canvas.put(x - 1, top + 1, "/", shirt)
    canvas.put(x, top + 1, "|", shirt)
    canvas.put(x + 1, top + 1, "\\", shirt)
    canvas.put(x - 1, top + 2, "/", PANTS)
    canvas.put(x + 1, top + 2, "\\", PANTS)


def render(pose: Pose, t: int) -> str:
    canvas = Canvas()
    if pose.flakes:
        for k in range(14):
            x = (k * 17 + t // 3) % WIDTH
            y = (k * 5 + t) % GROUND_ROW
            canvas.put(x, y, "*" if k % 3 == 0 else ".", FLAKE)
    for x in range(WIDTH):
        canvas.put(x, GROUND_ROW, "_", GROUND_STYLE)
    width = int(28 * pose.puddle)
    for x in range(MIDDLE_X - width, MIDDLE_X + width):
        canvas.put(x, GROUND_ROW, "~", PUDDLE)

    for cy, ry in ball_positions(pose.scales):
        draw_ball(canvas, cy, ry)
    if pose.face:
        draw_face_and_clothes(canvas)
    if pose.arms:
        draw_arms(canvas)
    if pose.hat is not None:
        draw_hat(canvas, pose.hat)

    for index, (x, hop) in enumerate(pose.kids):
        top = 13 if hop else 14
        draw_kid(canvas, x, top, SHIRTS[index % len(SHIRTS)])

    if pose.sparkle:
        for k, (x, y) in enumerate(SPARKLES):
            if (t + k) % 2 == 0:
                canvas.put(x, y, "*", SPARK)

    caption = pose.caption[:WIDTH]
    canvas.text((WIDTH - len(caption)) // 2, CAPTION_ROW, caption, CAPTION_STYLE)
    return canvas.render()


def lerp(a, b, p):
    return round(a + (b - a) * p)


def one_cycle() -> Iterator[Pose]:
    """One full story: stand, melt, children build it again, leave."""
    for _ in range(30):
        yield Pose(caption=STAND)

    for i in range(40):
        m = (i + 1) / 40
        drop = round(8 * min(1.0, max(0.0, (m - 0.2) / 0.4)))
        yield Pose(
            scales=(1 - m, 1 - m, 1 - m),
            hat=None if m >= 0.6 else drop,
            arms=m < 0.3,
            face=m < 0.2,
            puddle=m,
            flakes=False,
            caption=MELT,
        )

    for _ in range(15):
        yield Pose(scales=NOTHING, puddle=1.0, flakes=False, caption=EMPTY, **BARE)

    for i in range(18):
        p = (i + 1) / 18
        yield Pose(
            scales=NOTHING,
            puddle=1 - p,
            kids=((lerp(-2, 18, p), False), (lerp(62, 42, p), False)),
            flakes=False,
            caption=ARRIVE,
            **BARE,
        )

    for stage in range(3):  # bottom ball, then middle, then head
        for i in range(12):
            grown = [1.0] * stage + [(i + 1) / 12] + [0.0] * (2 - stage)
            yield Pose(scales=tuple(grown), kids=KIDS_AT, caption=BUILD, **BARE)

    for i in range(10):  # the hat slides on from above the picture
        p = (i + 1) / 10
        yield Pose(hat=round(-3 + 3 * p), arms=False, face=False, kids=KIDS_AT, caption=BUILD)

    for i in range(6):
        yield Pose(kids=KIDS_AT, face=i >= 3, caption=BUILD)

    for i in range(28):
        yield Pose(kids=((18, i % 2 == 0), (42, i % 2 == 1)), sparkle=True, caption=CELEBRATE)

    for i in range(14):
        p = (i + 1) / 14
        yield Pose(
            kids=((lerp(18, -2, p), False), (lerp(42, 62, p), False)),
            caption=LEAVE,
        )


def cycle_poses() -> Iterator[Pose]:
    while True:
        yield from one_cycle()


ONCE_POSE = Pose(kids=KIDS_AT, sparkle=True, caption=BUILT)


def animate(out) -> int:
    out.write(HIDE_CURSOR + CLEAR)
    try:
        for t, pose in enumerate(cycle_poses()):
            out.write(HOME + render(pose, t))
            out.flush()
            time.sleep(FRAME_SECONDS)
    finally:
        out.write(RESET + SHOW_CURSOR + "\n")
        out.flush()
    return 0


def main(argv=None, out=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    out = sys.stdout if out is None else out
    if "--once" in argv:
        out.write(render(ONCE_POSE, 0) + "\n")
        out.flush()
        return 0
    try:
        return animate(out)
    except KeyboardInterrupt:  # Ctrl+C is the normal way out
        return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main())
