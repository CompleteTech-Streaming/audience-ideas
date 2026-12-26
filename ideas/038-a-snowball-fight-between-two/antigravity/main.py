"""Terminal animation of a snowball fight between two gingerbread men."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import random
import signal
import sys
import time
from typing import List, Optional, Tuple

WIDTH = 60
HEIGHT = 18

# ANSI 256-color codes
RESET = "\x1b[0m"
BOLD = "\x1b[1m"

C_BORDER = "\x1b[38;5;117m"      # Frosty light blue
C_TITLE = "\x1b[1;38;5;231m"     # Bright white bold
C_SNOW = "\x1b[38;5;255m"        # Crisp snow white
C_SNOW_DIM = "\x1b[38;5;159m"    # Pale ice blue
C_STAR = "\x1b[38;5;229m"        # Soft star yellow
C_TREE = "\x1b[38;5;34m"         # Pine green
C_TREE_DARK = "\x1b[38;5;28m"    # Deep pine green
C_GINGER = "\x1b[38;5;172m"      # Warm gingerbread brown
C_ICING = "\x1b[1;38;5;231m"     # White icing
C_RED = "\x1b[1;38;5;196m"       # Candy red
C_GREEN = "\x1b[1;38;5;46m"      # Holly green
C_BLUE = "\x1b[1;38;5;39m"       # Frosting blue
C_GOLD = "\x1b[1;38;5;220m"      # Gold star/button
C_GROUND = "\x1b[38;5;195m"      # Snowy ground
C_FORT = "\x1b[38;5;153m"        # Packed snow fort
C_HINT = "\x1b[38;5;245m"        # Subtle gray


class Canvas:
    """Fixed-size 60x18 character and ANSI-color buffer."""

    def __init__(self, width: int = WIDTH, height: int = HEIGHT) -> None:
        self.width = width
        self.height = height
        self.chars: List[List[str]] = [[" "] * width for _ in range(height)]
        self.colors: List[List[str]] = [[""] * width for _ in range(height)]

    def put(self, x: int, y: int, ch: str, color: str = "") -> None:
        """Place a single character at (x, y) if within bounds."""
        if 0 <= x < self.width and 0 <= y < self.height and ch:
            self.chars[y][x] = ch[0]
            self.colors[y][x] = color

    def put_text(self, x: int, y: int, text: str, color: str = "") -> None:
        """Write a string horizontally starting at (x, y), clipping to bounds."""
        if not (0 <= y < self.height):
            return
        for idx, ch in enumerate(text):
            cx = x + idx
            if 0 <= cx < self.width:
                self.chars[y][cx] = ch
                self.colors[y][cx] = color

    def render(self, use_color: bool = True) -> str:
        """Render the canvas into newline-separated lines."""
        lines: List[str] = []
        for y in range(self.height):
            row_chars = self.chars[y]
            if not use_color:
                lines.append("".join(row_chars))
                continue

            row_colors = self.colors[y]
            parts: List[str] = []
            current_color = ""
            for x in range(self.width):
                col = row_colors[x]
                if col != current_color:
                    if current_color:
                        parts.append(RESET)
                    if col:
                        parts.append(col)
                    current_color = col
                parts.append(row_chars[x])
            if current_color:
                parts.append(RESET)
            lines.append("".join(parts))
        return "\n".join(lines)


@dataclass
class Snowflake:
    x: float
    y: float
    speed: float
    drift: float
    glyph: str


@dataclass
class Snowball:
    x: float
    y: float
    vx: float
    vy: float
    owner: str  # "ginger" or "snap"
    trail: List[Tuple[int, int]] = field(default_factory=list)


@dataclass
class BurstParticle:
    x: float
    y: float
    vx: float
    vy: float
    ttl: int
    glyph: str


@dataclass
class Fighter:
    name: str
    x: int
    facing: int  # +1 for right, -1 for left
    score: int = 0
    pose: str = "idle"  # "idle", "throw", "hit"
    pose_timer: int = 0
    cooldown: int = 10


class SnowballFight:
    """Simulation state for the gingerbread snowball fight."""

    def __init__(self, seed: int = 42) -> None:
        self.rng = random.Random(seed)
        self.tick = 0
        self.ginger = Fighter(name="Ginger", x=5, facing=1, cooldown=4)
        self.snap = Fighter(name="Snap", x=48, facing=-1, cooldown=14)
        self.snowballs: List[Snowball] = []
        self.particles: List[BurstParticle] = []
        self.flakes: List[Snowflake] = self._init_flakes()
        self.stars: List[Tuple[int, int, int]] = [
            (4, 3, 0), (14, 2, 3), (22, 4, 6),
            (37, 3, 2), (45, 2, 5), (54, 4, 1),
        ]

    def _init_flakes(self) -> List[Snowflake]:
        glyphs = ["*", "·", "·", "❄"]
        flakes: List[Snowflake] = []
        for _ in range(18):
            flakes.append(
                Snowflake(
                    x=self.rng.uniform(2, WIDTH - 3),
                    y=self.rng.uniform(2, 13),
                    speed=self.rng.uniform(0.18, 0.38),
                    drift=self.rng.uniform(-0.12, 0.12),
                    glyph=self.rng.choice(glyphs),
                )
            )
        return flakes

    def _spawn_snowball(self, fighter: Fighter) -> None:
        if fighter.name == "Ginger":
            sx = float(fighter.x + 7)
            tx = float(self.snap.x + 2)
        else:
            sx = float(fighter.x - 1)
            tx = float(self.ginger.x + 3)

        sy = 9.0
        flight_ticks = self.rng.randint(15, 20)
        gravity = 0.085
        vx = (tx - sx) / flight_ticks
        # Aim near head/torso (y ~ 8.5 to 10.5)
        ty = self.rng.uniform(8.2, 11.2)
        vy = (ty - sy - 0.5 * gravity * flight_ticks * flight_ticks) / flight_ticks

        self.snowballs.append(
            Snowball(x=sx, y=sy, vx=vx, vy=vy, owner=fighter.name.lower())
        )
        fighter.pose = "throw"
        fighter.pose_timer = 5
        fighter.cooldown = self.rng.randint(18, 30)

    def _spawn_burst(self, x: float, y: float, count: int = 8) -> None:
        glyphs = ["*", "✦", "·", "o"]
        for _ in range(count):
            self.particles.append(
                BurstParticle(
                    x=x,
                    y=y,
                    vx=self.rng.uniform(-0.65, 0.65),
                    vy=self.rng.uniform(-0.55, 0.25),
                    ttl=self.rng.randint(4, 8),
                    glyph=self.rng.choice(glyphs),
                )
            )

    def step(self) -> None:
        """Advance the simulation by one frame."""
        self.tick += 1

        # Update snowflakes
        for flake in self.flakes:
            flake.y += flake.speed
            flake.x += flake.drift
            if flake.y >= 14.0:
                flake.y = 2.0
                flake.x = self.rng.uniform(2, WIDTH - 3)
            if flake.x < 2:
                flake.x = WIDTH - 3
            elif flake.x > WIDTH - 3:
                flake.x = 2

        # Update fighters
        for fighter in (self.ginger, self.snap):
            if fighter.pose_timer > 0:
                fighter.pose_timer -= 1
                if fighter.pose_timer == 0:
                    fighter.pose = "idle"
            if fighter.cooldown > 0:
                fighter.cooldown -= 1
            elif len(self.snowballs) < 3:
                self._spawn_snowball(fighter)

        # Update snowballs
        gravity = 0.085
        active_balls: List[Snowball] = []
        for ball in self.snowballs:
            ball.trail.append((int(round(ball.x)), int(round(ball.y))))
            if len(ball.trail) > 4:
                ball.trail.pop(0)

            ball.x += ball.vx
            ball.y += ball.vy
            ball.vy += gravity

            ix, iy = int(round(ball.x)), int(round(ball.y))
            hit = False

            # Check hit on Snap
            if ball.owner == "ginger" and self.snap.x <= ix <= self.snap.x + 5 and 7 <= iy <= 12:
                self.ginger.score += 1
                self.snap.pose = "hit"
                self.snap.pose_timer = 7
                self._spawn_burst(ball.x, ball.y, count=10)
                hit = True
            # Check hit on Ginger
            elif ball.owner == "snap" and self.ginger.x <= ix <= self.ginger.x + 5 and 7 <= iy <= 12:
                self.snap.score += 1
                self.ginger.pose = "hit"
                self.ginger.pose_timer = 7
                self._spawn_burst(ball.x, ball.y, count=10)
                hit = True
            # Check hit on snow forts or ground
            elif (13 <= ix <= 17 or 42 <= ix <= 46) and iy >= 11:
                self._spawn_burst(ball.x, 11.0, count=6)
                hit = True
            elif iy >= 14 or ix <= 1 or ix >= WIDTH - 2:
                self._spawn_burst(ball.x, min(ball.y, 13.5), count=5)
                hit = True

            if not hit:
                active_balls.append(ball)

        self.snowballs = active_balls

        # Update burst particles
        next_particles: List[BurstParticle] = []
        for p in self.particles:
            p.x += p.vx
            p.y += p.vy
            p.vy += 0.08
            p.ttl -= 1
            if p.ttl > 0:
                next_particles.append(p)
        self.particles = next_particles

    def render_frame(self, use_color: bool = True) -> str:
        """Draw the current simulation state onto a 60x18 Canvas."""
        canvas = Canvas(WIDTH, HEIGHT)
        self._draw_sky_and_tree(canvas)
        self._draw_ground_and_forts(canvas)
        self._draw_fighter(canvas, self.ginger)
        self._draw_fighter(canvas, self.snap)
        self._draw_snowballs_and_particles(canvas)
        self._draw_border_and_hud(canvas)
        return canvas.render(use_color=use_color)

    def _draw_border_and_hud(self, canvas: Canvas) -> None:
        canvas.put(0, 0, "╭", C_BORDER)
        canvas.put_text(1, 0, "─" * (WIDTH - 2), C_BORDER)
        canvas.put(WIDTH - 1, 0, "╮", C_BORDER)

        title = " ❄ GINGERBREAD SNOWBALL FIGHT ❄ "
        title_x = (WIDTH - len(title)) // 2
        canvas.put_text(title_x, 0, title, C_TITLE)

        for y in range(1, HEIGHT - 1):
            canvas.put(0, y, "│", C_BORDER)
            canvas.put(WIDTH - 1, y, "│", C_BORDER)

        canvas.put(0, HEIGHT - 1, "╰", C_BORDER)
        canvas.put_text(1, HEIGHT - 1, "─" * (WIDTH - 2), C_BORDER)
        canvas.put(WIDTH - 1, HEIGHT - 1, "╯", C_BORDER)

        hint = " Ctrl+C to quit "
        canvas.put_text(WIDTH - len(hint) - 3, HEIGHT - 1, hint, C_HINT)

        # Scoreboard on row 1
        canvas.put_text(3, 1, "Ginger", C_GINGER)
        canvas.put_text(10, 1, f"[{self.ginger.score:02d}]", C_RED)
        canvas.put_text(27, 1, "* vs *", C_SNOW_DIM)
        canvas.put_text(45, 1, f"[{self.snap.score:02d}]", C_BLUE)
        canvas.put_text(52, 1, "Snap", C_GINGER)

    def _draw_sky_and_tree(self, canvas: Canvas) -> None:
        # Twinkling stars
        for sx, sy, phase in self.stars:
            twinkle = (self.tick + phase) % 12
            if twinkle < 7:
                glyph = "✦" if twinkle < 3 else "·"
                canvas.put(sx, sy, glyph, C_STAR)

        # Falling snowflakes
        for flake in self.flakes:
            fx = int(round(flake.x))
            fy = int(round(flake.y))
            color = C_SNOW if flake.glyph in ("*", "❄") else C_SNOW_DIM
            canvas.put(fx, fy, flake.glyph, color)

        # Center background pine tree (symmetrical around x=29)
        canvas.put(29, 6, "✦", C_GOLD)
        canvas.put_text(28, 7, "/ \\", C_TREE)
        canvas.put_text(27, 8, "/ ❄ \\", C_TREE)
        canvas.put_text(26, 9, "/  *  \\", C_TREE)
        canvas.put_text(25, 10, "/ *   ❄ \\", C_TREE_DARK)
        canvas.put_text(24, 11, "/  ❄   *  \\", C_TREE_DARK)
        canvas.put_text(24, 12, "▀▀▀▀▀▀▀▀▀▀▀", C_TREE_DARK)
        canvas.put_text(28, 13, "███", C_GINGER)
        # Highlight ornaments and snow on tree
        canvas.put(29, 8, "❄", C_SNOW)
        canvas.put(29, 9, "*", C_RED)
        canvas.put(27, 10, "*", C_GOLD)
        canvas.put(31, 10, "❄", C_SNOW)
        canvas.put(27, 11, "❄", C_SNOW)
        canvas.put(31, 11, "*", C_RED)

    def _draw_ground_and_forts(self, canvas: Canvas) -> None:
        # Snowy ground rows 14..16 (58 chars inside border)
        ground_line = ("▁▂▁▁▃▂▁▁▁▂▁▁▁▁▂▁▁▁▂▃▁▁▁▁▁▂▁▁▁▁▂▁▁▁▁▂▁▁▁▁▁▂▃▁▁▁▁▂▁▁▁▁▂▁▁▁▁▁")
        canvas.put_text(1, 14, ground_line[: WIDTH - 2], C_GROUND)
        canvas.put_text(2, 15, "~  ·    ~     *      ~    ·      ~     *    ·     ~", C_SNOW_DIM)
        canvas.put_text(3, 16, "·    ~    ·      ~     ·     *     ~     ·     ~", C_SNOW_DIM)

        # Left snow fort & spare snowballs
        canvas.put_text(14, 11, "▄███▄", C_SNOW)
        canvas.put_text(14, 12, "█████", C_FORT)
        canvas.put_text(14, 13, "█████", C_FORT)
        canvas.put_text(12, 13, "oo", C_SNOW)

        # Right snow fort & spare snowballs
        canvas.put_text(41, 11, "▄███▄", C_SNOW)
        canvas.put_text(41, 12, "█████", C_FORT)
        canvas.put_text(41, 13, "█████", C_FORT)
        canvas.put_text(46, 13, "oo", C_SNOW)

    def _draw_fighter(self, canvas: Canvas, fighter: Fighter) -> None:
        x = fighter.x
        btn_color = C_RED if fighter.name == "Ginger" else C_BLUE
        btn2_color = C_GREEN if fighter.name == "Ginger" else C_GOLD

        if fighter.pose == "hit":
            # Ducking with playful snow poof
            canvas.put_text(x + 1, 8, "* ✦ *", C_SNOW)
            canvas.put_text(x + 1, 9, "╭───╮", C_GINGER)
            canvas.put_text(x + 1, 10, "│>‿<│", C_GINGER)
            canvas.put_text(x + 2, 10, ">‿<", C_ICING)
            canvas.put_text(x, 11, "╭┴───┴╮", C_GINGER)
            canvas.put_text(x + 1, 12, "╯   ╰", C_GINGER)
            return

        # Normal or throwing pose (5-char head/torso, 7-char shoulders)
        canvas.put_text(x + 1, 7, "╭───╮", C_GINGER)
        canvas.put_text(x + 1, 8, "│•‿•│", C_GINGER)
        face = "•ᴗ•" if fighter.pose == "throw" else "•‿•"
        canvas.put_text(x + 2, 8, face, C_ICING)

        if fighter.pose == "throw":
            if fighter.facing == 1:
                canvas.put_text(x, 9, "╭┴───┴─○", C_GINGER)
                canvas.put(x + 7, 9, "○", C_SNOW)
            else:
                canvas.put_text(x - 1, 9, "○─┴───┴╮", C_GINGER)
                canvas.put(x - 1, 9, "○", C_SNOW)
        else:
            canvas.put_text(x, 9, "╭┴───┴╮", C_GINGER)
            if fighter.facing == 1:
                canvas.put(x + 7, 9, "●", C_SNOW)
            else:
                canvas.put(x - 1, 9, "●", C_SNOW)

        canvas.put_text(x + 1, 10, "│ ● │", C_GINGER)
        canvas.put(x + 3, 10, "●", btn_color)

        canvas.put_text(x + 1, 11, "│ ● │", C_GINGER)
        canvas.put(x + 3, 11, "●", btn2_color)

        canvas.put_text(x + 1, 12, "╯   ╰", C_GINGER)

    def _draw_snowballs_and_particles(self, canvas: Canvas) -> None:
        for ball in self.snowballs:
            for idx, (tx, ty) in enumerate(ball.trail):
                glyph = "·" if idx < 2 else "˙"
                canvas.put(tx, ty, glyph, C_SNOW_DIM)
            bx = int(round(ball.x))
            by = int(round(ball.y))
            canvas.put(bx, by, "●", C_SNOW)

        for p in self.particles:
            px = int(round(p.x))
            py = int(round(p.y))
            color = C_SNOW if p.ttl > 3 else C_SNOW_DIM
            canvas.put(px, py, p.glyph, color)


def run_once(seed: int = 42, steps: int = 24) -> str:
    """Advance simulation to a lively frame and return the rendered picture."""
    sim = SnowballFight(seed=seed)
    for _ in range(steps):
        sim.step()
    return sim.render_frame(use_color=True)


def run_animation(fps: float = 15.0, seed: int = 42) -> int:
    """Run the endless terminal animation until Ctrl+C."""
    sim = SnowballFight(seed=seed)
    interval = 1.0 / fps
    stop = False

    def _handle_sigint(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    prev_handler = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGINT, _handle_sigint)

    try:
        sys.stdout.write("\x1b[?25l\x1b[2J")
        sys.stdout.flush()
        while not stop:
            start = time.monotonic()
            sim.step()
            frame = sim.render_frame(use_color=True)
            sys.stdout.write("\x1b[H" + frame)
            sys.stdout.flush()
            elapsed = time.monotonic() - start
            remaining = interval - elapsed
            if remaining > 0:
                time.sleep(remaining)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, prev_handler)
        sys.stdout.write(f"{RESET}\x1b[?25h\n")
        sys.stdout.flush()
    return 0


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="A snowball fight between two gingerbread men."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    """Entry point for CLI execution."""
    args = parse_args(argv)
    if args.once:
        print(run_once())
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
