"""Terminal animation: a snowman melting and being built again by children."""

from __future__ import annotations

import argparse
import re
import sys
import time

WIDTH = 60
HEIGHT = 18
INNER_W = WIDTH - 2
INNER_H = HEIGHT - 2

ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

# ANSI 16/256-color helpers (standard library only, no external deps)
RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

C_BORDER = "\x1b[38;5;111m"   # soft winter blue
C_TITLE = "\x1b[1;38;5;231m"  # bright white
C_SNOW = "\x1b[1;38;5;231m"   # bright white
C_SHADE = "\x1b[38;5;195m"    # icy pale blue
C_GROUND = "\x1b[38;5;159m"   # snowy ground cyan-white
C_SUN = "\x1b[1;38;5;220m"    # warm golden yellow
C_RAY = "\x1b[38;5;214m"      # warm orange-yellow
C_CLOUD = "\x1b[38;5;250m"    # light grey cloud
C_FLAKE = "\x1b[38;5;195m"    # snowflake icy blue
C_HAT = "\x1b[38;5;236m"      # dark charcoal hat
C_RIBBON = "\x1b[1;38;5;196m" # red hat ribbon / scarf
C_CARROT = "\x1b[1;38;5;208m" # orange carrot nose
C_COAL = "\x1b[38;5;234m"     # dark coal eyes/buttons
C_STICK = "\x1b[38;5;130m"    # brown stick arms
C_PUDDLE = "\x1b[1;38;5;39m"  # bright water blue
C_KID1 = "\x1b[1;38;5;196m"   # child 1 red coat/hat
C_KID2 = "\x1b[1;38;5;46m"    # child 2 green coat/hat
C_SKIN = "\x1b[38;5;223m"     # warm peach
C_PANTS = "\x1b[38;5;27m"     # blue pants
C_TEXT = "\x1b[38;5;252m"     # soft status text
C_TREE = "\x1b[38;5;34m"      # evergreen pine


class Canvas:
    """Fixed-size 2D character + ANSI color buffer for a 58x16 inner scene."""

    def __init__(self, width: int = INNER_W, height: int = INNER_H) -> None:
        self.width = width
        self.height = height
        self.chars: list[list[str]] = [[" "] * width for _ in range(height)]
        self.colors: list[list[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, text: str, color: str = "") -> None:
        """Draw a string horizontally at (x, y), clipping to canvas bounds."""
        if y < 0 or y >= self.height:
            return
        for i, ch in enumerate(text):
            cx = x + i
            if 0 <= cx < self.width:
                self.chars[y][cx] = ch
                self.colors[y][cx] = color

    def put_sprite(self, x: int, y: int, lines: list[tuple[str, str]]) -> None:
        """Draw a multi-line sprite of (text, color) tuples; spaces are transparent."""
        for dy, (line, color) in enumerate(lines):
            cy = y + dy
            if cy < 0 or cy >= self.height:
                continue
            for dx, ch in enumerate(line):
                if ch != " ":
                    cx = x + dx
                    if 0 <= cx < self.width:
                        self.chars[cy][cx] = ch
                        self.colors[cy][cx] = color

    def render_rows(self) -> list[str]:
        """Render the inner canvas rows with minimal ANSI color switches."""
        rows: list[str] = []
        for y in range(self.height):
            parts: list[str] = []
            cur_color = ""
            for x in range(self.width):
                col = self.colors[y][x]
                if col != cur_color:
                    parts.append(RESET if col == "" else col)
                    cur_color = col
                parts.append(self.chars[y][x])
            if cur_color:
                parts.append(RESET)
            rows.append("".join(parts))
        return rows


def visible_len(line: str) -> int:
    """Return the printable character length of a line without ANSI escapes."""
    return len(ANSI_RE.sub("", line))


def draw_backdrop(canvas: Canvas, frame: int, warm: bool) -> None:
    """Draw snowy ground, evergreen trees, sky weather, and snowflakes."""
    # Ground line at y=13, snowy hills below
    canvas.put(0, 13, "_" * INNER_W, C_GROUND)
    canvas.put(0, 14, "~" * INNER_W, C_SHADE)
    canvas.put(0, 15, " " * INNER_W, "")

    # Small evergreen trees on far left and far right
    tree_left = [
        ("  ^  ", C_TREE),
        (" /|\\ ", C_TREE),
        ("/_|_\\", C_TREE),
        ("  |  ", C_STICK),
    ]
    canvas.put_sprite(1, 9, tree_left)
    canvas.put_sprite(52, 9, tree_left)

    if warm:
        # Bright sun in top-right with animated rays
        pulse = (frame // 2) % 2
        if pulse == 0:
            sun = [
                (" \\ | / ", C_RAY),
                ("--(O)--", C_SUN),
                (" / | \\ ", C_RAY),
            ]
        else:
            sun = [
                ("  \\|/  ", C_RAY),
                (" -(O)- ", C_SUN),
                ("  /|\\  ", C_RAY),
            ]
        canvas.put_sprite(48, 1, sun)
    else:
        # Winter cloud + falling snowflakes
        cloud = [
            (" .--~~-. ", C_CLOUD),
            ("(_______)", C_CLOUD),
        ]
        canvas.put_sprite(46, 1, cloud)

        # Deterministic drifting snowflakes
        flakes = [
            (7, 1, "*"), (15, 3, "."), (22, 0, "+"), (31, 2, "*"),
            (39, 1, "."), (44, 4, "*"), (11, 5, "+"), (26, 4, "."),
            (35, 5, "*"), (50, 5, "."), (19, 6, "*"), (41, 6, "+"),
        ]
        for idx, (fx, fy, glyph) in enumerate(flakes):
            y = (fy + frame + idx) % 12
            x = (fx + (frame // 2 + idx) % 3 - 1) % INNER_W
            if canvas.chars[y][x] == " ":
                canvas.put(x, y, glyph, C_FLAKE)


def draw_full_snowman(canvas: Canvas, x: int = 24, happy: bool = True) -> None:
    """Draw the complete, proud snowman centered around x."""
    # Top hat
    canvas.put(x + 3, 4, "___", C_HAT)
    canvas.put(x + 2, 5, "|===|", C_RIBBON)
    canvas.put(x + 1, 6, "-------", C_HAT)
    # Head
    canvas.put(x + 2, 7, "(", C_SNOW)
    canvas.put(x + 3, 7, "o", C_COAL)
    canvas.put(x + 4, 7, ">", C_CARROT)
    canvas.put(x + 5, 7, "o", C_COAL)
    canvas.put(x + 6, 7, ")", C_SNOW)
    # Scarf
    canvas.put(x + 2, 8, "=====", C_RIBBON)
    canvas.put(x + 7, 8, "\\", C_RIBBON)
    # Middle torso + stick arms
    arm_l = "\\" if happy else "/"
    arm_r = "/" if happy else "\\"
    canvas.put(x, 9, arm_l, C_STICK)
    canvas.put(x + 1, 9, "(", C_SNOW)
    canvas.put(x + 4, 9, "*", C_COAL)
    canvas.put(x + 7, 9, ")", C_SNOW)
    canvas.put(x + 8, 9, arm_r, C_STICK)

    canvas.put(x + 1, 10, "(", C_SNOW)
    canvas.put(x + 4, 10, "*", C_COAL)
    canvas.put(x + 7, 10, ")", C_SNOW)
    # Base snowball
    canvas.put(x, 11, "(", C_SNOW)
    canvas.put(x + 4, 11, "*", C_COAL)
    canvas.put(x + 8, 11, ")", C_SNOW)
    canvas.put(x, 12, "(_______)", C_SNOW)


def draw_melting_snowman(canvas: Canvas, stage: int, x: int = 24) -> None:
    """Draw the snowman melting through 4 progressive stages (0..3)."""
    if stage == 0:
        # Stage 0: Tilted hat, drips, small puddle
        canvas.put(x + 4, 5, "___", C_HAT)
        canvas.put(x + 3, 6, "|===|", C_RIBBON)
        canvas.put(x + 2, 7, "-------", C_HAT)
        canvas.put(x + 2, 8, "(", C_SNOW)
        canvas.put(x + 3, 8, "o", C_COAL)
        canvas.put(x + 4, 8, "v", C_CARROT)
        canvas.put(x + 5, 8, "o", C_COAL)
        canvas.put(x + 6, 8, ")", C_SNOW)
        canvas.put(x + 2, 9, "~~~~=", C_RIBBON)
        canvas.put(x + 1, 10, "(  *  )", C_SNOW)
        canvas.put(x + 7, 10, "\\", C_STICK)
        canvas.put(x, 11, "(   *   )", C_SNOW)
        canvas.put(x, 12, "(_______)", C_SHADE)
        canvas.put(x + 9, 13, "~~~", C_PUDDLE)
    elif stage == 1:
        # Stage 1: Shrinking middle, drooping sticks, wider puddle
        canvas.put(x + 3, 8, "___", C_HAT)
        canvas.put(x + 2, 9, "-===-", C_HAT)
        canvas.put(x + 2, 10, "(", C_SNOW)
        canvas.put(x + 3, 10, "o", C_COAL)
        canvas.put(x + 4, 10, "v", C_CARROT)
        canvas.put(x + 5, 10, "o", C_COAL)
        canvas.put(x + 6, 10, ")", C_SNOW)
        canvas.put(x + 1, 11, "/(  *  )\\", C_SHADE)
        canvas.put(x, 12, "(_______)", C_SHADE)
        canvas.put(x - 2, 13, "~~~", C_PUDDLE)
        canvas.put(x + 9, 13, "~~~~", C_PUDDLE)
    elif stage == 2:
        # Stage 2: Small slush mound + hat sliding off
        canvas.put(x + 4, 10, "___", C_HAT)
        canvas.put(x + 3, 11, "-===-", C_HAT)
        canvas.put(x + 1, 12, "(", C_SHADE)
        canvas.put(x + 2, 12, "o", C_COAL)
        canvas.put(x + 3, 12, "v", C_CARROT)
        canvas.put(x + 4, 12, "o", C_COAL)
        canvas.put(x + 5, 12, "__)", C_SHADE)
        canvas.put(x - 3, 13, "~~~~", C_PUDDLE)
        canvas.put(x + 8, 13, "~~~~~", C_PUDDLE)
    else:
        # Stage 3: Melted into a shimmering puddle with hat, carrot & sticks
        canvas.put(x + 1, 12, "___", C_HAT)
        canvas.put(x, 13, "~", C_PUDDLE)
        canvas.put(x + 1, 13, "-=-", C_HAT)
        canvas.put(x + 4, 13, "~~", C_PUDDLE)
        canvas.put(x + 6, 13, ">", C_CARROT)
        canvas.put(x + 7, 13, "~", C_PUDDLE)
        canvas.put(x + 8, 13, "o o", C_COAL)
        canvas.put(x + 11, 13, "~~~", C_PUDDLE)
        canvas.put(x + 2, 14, "~~~~~~~", C_PUDDLE)


def draw_child(
    canvas: Canvas,
    x: int,
    y: int,
    coat_color: str,
    pose: str = "stand",
) -> None:
    """Draw a child figure (4 rows tall) in various poses."""
    # Beanie + face
    canvas.put(x + 1, y, "^", coat_color)
    canvas.put(x + 1, y + 1, "O", C_SKIN)
    if pose == "cheer":
        canvas.put(x, y + 1, "\\", coat_color)
        canvas.put(x + 2, y + 1, "/", coat_color)
        canvas.put(x + 1, y + 2, "|", coat_color)
    elif pose == "push_right":
        canvas.put(x + 1, y + 2, "|>", coat_color)
    elif pose == "push_left":
        canvas.put(x, y + 2, "<|", coat_color)
    elif pose == "reach_right":
        canvas.put(x + 2, y + 1, "/", coat_color)
        canvas.put(x + 1, y + 2, "|", coat_color)
    elif pose == "reach_left":
        canvas.put(x, y + 1, "\\", coat_color)
        canvas.put(x + 1, y + 2, "|", coat_color)
    else:  # stand / watch
        canvas.put(x, y + 2, "/|\\", coat_color)
    # Legs
    canvas.put(x, y + 3, "/ \\", C_PANTS)


def draw_rebuilding(canvas: Canvas, step: int, x: int = 24) -> None:
    """Draw the children rolling snowballs and rebuilding the snowman."""
    # Lingering puddle shrinking away as the snowman is rebuilt
    if step < 16:
        canvas.put(x + 10, 13, "~~~", C_PUDDLE)

    if step < 6:
        # Left child rolls base snowball toward center
        ball_x = 12 + step * 2
        if step < 2:
            canvas.put(ball_x, 12, "( )", C_SNOW)
        elif step < 4:
            canvas.put(ball_x, 11, " ___ ", C_SNOW)
            canvas.put(ball_x, 12, "(___)", C_SNOW)
        else:
            canvas.put(ball_x, 11, "(   *   )", C_SNOW)
            canvas.put(ball_x, 12, "(_______)", C_SNOW)
        draw_child(canvas, ball_x - 3, 9, C_KID1, "push_right")
        draw_child(canvas, 40, 9, C_KID2, "cheer")
    elif step < 12:
        # Base is in place; right child rolls middle snowball from right
        canvas.put(x, 11, "(   *   )", C_SNOW)
        canvas.put(x, 12, "(_______)", C_SNOW)
        sub = step - 6
        ball_x = 39 - sub * 2
        canvas.put(ball_x, 11, " ___ ", C_SNOW)
        canvas.put(ball_x, 12, "( * )", C_SNOW)
        draw_child(canvas, 17, 9, C_KID1, "cheer")
        draw_child(canvas, ball_x + 5, 9, C_KID2, "push_left")
    elif step < 16:
        # Middle stacked! Children place the scarf, carrot, arms & top hat
        canvas.put(x, 9, "\\", C_STICK)
        canvas.put(x + 1, 9, "(", C_SNOW)
        canvas.put(x + 4, 9, "*", C_COAL)
        canvas.put(x + 7, 9, ")", C_SNOW)
        canvas.put(x + 8, 9, "/", C_STICK)
        canvas.put(x + 1, 10, "(", C_SNOW)
        canvas.put(x + 4, 10, "*", C_COAL)
        canvas.put(x + 7, 10, ")", C_SNOW)
        canvas.put(x, 11, "(", C_SNOW)
        canvas.put(x + 4, 11, "*", C_COAL)
        canvas.put(x + 8, 11, ")", C_SNOW)
        canvas.put(x, 12, "(_______)", C_SNOW)
        canvas.put(x + 2, 7, "(", C_SNOW)
        canvas.put(x + 3, 7, "o", C_COAL)
        canvas.put(x + 4, 7, ">", C_CARROT)
        canvas.put(x + 5, 7, "o", C_COAL)
        canvas.put(x + 6, 7, ")", C_SNOW)
        canvas.put(x + 2, 8, "=====", C_RIBBON)
        canvas.put(x + 7, 8, "\\", C_RIBBON)
        draw_child(canvas, 18, 9, C_KID1, "reach_right")
        draw_child(canvas, 35, 9, C_KID2, "reach_left")
        # Hat floating into place with brim
        hat_y = 3 if step < 14 else 4
        canvas.put(x + 3, hat_y, "___", C_HAT)
        canvas.put(x + 2, hat_y + 1, "|===|", C_RIBBON)
        canvas.put(x + 1, hat_y + 2, "-------", C_HAT)
    else:
        # Finished snowman + cheering children!
        draw_full_snowman(canvas, x=x, happy=True)
        draw_child(canvas, 16, 9, C_KID1, "cheer")
        draw_child(canvas, 38, 9, C_KID2, "cheer")


def render_frame(frame: int) -> list[str]:
    """Build one complete 60x18 terminal frame for the given animation tick."""
    total_cycle = 64
    t = frame % total_cycle

    canvas = Canvas()

    if t < 12:
        # Phase 1: Complete snowman in winter snow
        draw_backdrop(canvas, frame, warm=False)
        draw_full_snowman(canvas, happy=True)
        pose = "cheer" if (t // 3) % 2 == 0 else "stand"
        draw_child(canvas, 16, 9, C_KID1, pose)
        draw_child(canvas, 38, 9, C_KID2, pose)
        caption = "Snowman stands tall!"
    elif t < 34:
        # Phase 2: Warm sun melts the snowman
        draw_backdrop(canvas, frame, warm=True)
        melt_t = t - 12
        stage = min(3, melt_t // 6)
        draw_melting_snowman(canvas, stage=stage)
        draw_child(canvas, 15, 9, C_KID1, "stand")
        draw_child(canvas, 39, 9, C_KID2, "stand")
        captions = [
            "Oh no, the sun is out!",
            "The snowman is melting...",
            "Slipping into a puddle!",
            "Melted away!",
        ]
        caption = captions[stage]
    else:
        # Phase 3: Snowflakes return & children rebuild
        draw_backdrop(canvas, frame, warm=False)
        step = t - 34
        draw_rebuilding(canvas, step=step)
        if step < 6:
            caption = "Fresh snow! Rolling a new base..."
        elif step < 12:
            caption = "Stacking the middle snowball!"
        elif step < 16:
            caption = "Adding scarf, carrot & top hat!"
        else:
            caption = "Hooray! Built again!"

    # Place centered caption on bottom snow row (y=15)
    cap_x = max(1, (INNER_W - len(caption)) // 2)
    canvas.put(cap_x, 15, caption, C_TEXT)

    # Assemble 60x18 framed output
    title = " Snowman's Day "
    top_bar = f"{C_BORDER}╭─{C_TITLE}{title}{C_BORDER}" + "─" * (INNER_W - 1 - len(title)) + f"╮{RESET}"
    bot_bar = f"{C_BORDER}╰" + "─" * INNER_W + f"╯{RESET}"

    lines = [top_bar]
    for row in canvas.render_rows():
        lines.append(f"{C_BORDER}│{RESET}{row}{C_BORDER}│{RESET}")
    lines.append(bot_bar)
    return lines


def render_once_lines() -> list[str]:
    """Return the single finished picture for --once (children rebuilding)."""
    # Frame 49 shows the snowman being finished with both children helping
    return render_frame(49)


def run_once() -> None:
    """Print one finished 60x18 picture in color and exit."""
    for line in render_once_lines():
        sys.stdout.write(line + "\n")
    sys.stdout.flush()


def run_animation(fps: float = 6.0) -> None:
    """Run the endless 60x18 terminal animation until Ctrl+C."""
    delay = 1.0 / fps
    frame = 0
    # Hide cursor and clear screen
    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    try:
        while True:
            lines = render_frame(frame)
            sys.stdout.write("\x1b[H" + "\n".join(lines))
            sys.stdout.flush()
            frame += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        # Restore cursor and colors, move to clean line
        sys.stdout.write(f"{RESET}\x1b[?25h\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """Entry point for the snowman terminal program."""
    parser = argparse.ArgumentParser(
        description="A snowman melting and being built again by children."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in color and exit.",
    )
    args = parser.parse_args(argv)
    if args.once:
        run_once()
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
