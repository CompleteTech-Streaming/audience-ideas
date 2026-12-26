#!/usr/bin/env python3
"""A fireplace whose flames slowly spell "Merry Christmas" in the terminal.

Run `main.py` for the animation (Ctrl+C ends it) or `main.py --once` for one picture.
"""

from __future__ import annotations

import argparse
import random
import sys
import time

WIDTH = 60
HEIGHT = 18
FIRE_H = 15                 # rows 0..14 hold flames; row 14 is the bed of embers
TEXT = "Merry Christmas"
TEXT_TOP = 4                # the letters live in rows 4..8
GLYPH_H = 5
LETTER_EVERY = 12           # frames between letters catching fire (about 0.6 s)
HOLD_FRAMES = 100           # how long the full message stays lit (about 5 s)
FPS = 20
ONCE_SEED = 37
MAX_HEAT = 36

RESET = "\033[0m"
HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
HOME = "\033[H"
CLEAR = "\033[2J"
FG = "\033[38;5;%dm"

# Flame ramp: heat 1..MAX_HEAT maps to a character and a 256-colour code.
RAMP = [
    (".", 52), (":", 88), ("-", 124), ("=", 160), ("+", 196),
    ("*", 202), ("#", 208), ("%", 214), ("@", 226), ("@", 230),
]

# 3-wide glyphs, 5 rows tall. Lowercase letters sit on rows 1..4 (x-height).
GLYPHS = {
    "M": ["#.#", "###", "#.#", "#.#", "#.#"],
    "C": ["###", "#..", "#..", "#..", "###"],
    "e": ["...", "###", "#.#", "###", "#.."],
    "r": ["...", "##.", "#..", "#..", "#.."],
    "y": ["...", "#.#", "#.#", ".##", "..#"],
    "h": ["#..", "#..", "###", "#.#", "#.#"],
    "i": [".#.", "...", ".#.", ".#.", ".#."],
    "s": ["...", "###", "#..", "..#", "###"],
    "t": [".#.", "###", ".#.", ".#.", "..#"],
    "m": ["...", "###", "###", "#.#", "#.#"],
    "a": ["...", "###", "..#", "###", "###"],
    "n": ["...", "##.", "#.#", "#.#", "#.#"],
}

# Coloured log art and hearth under the flames (rows 15..17).
ART = [
    ("  ▄█████████▄▄        ▄███████████▄", 94),
    (" ▄██████████████████████████████████▄", 130),
    ("▀" * WIDTH, 245),
]


def layout() -> dict[tuple[int, int], int]:
    """Map each lit pixel (x, y) of the message to its letter number."""
    cells: dict[tuple[int, int], int] = {}
    x = (WIDTH - _text_width()) // 2
    letter = 0
    for ch in TEXT:
        if ch == " ":
            x += 2
            continue
        # Every glyph is 5 rows, so lowercase ones carry a blank first row and
        # sit on the same baseline as the capitals.
        for dy, row in enumerate(GLYPHS[ch]):
            for dx, pixel in enumerate(row):
                if pixel == "#":
                    cells[(x + dx, TEXT_TOP + dy)] = letter
        letter += 1
        x += 4
    return cells


def _text_width() -> int:
    width = 0
    for ch in TEXT:
        width += 2 if ch == " " else 4
    return width - 1


MESSAGE_CELLS = layout()
LETTERS = len(set(MESSAGE_CELLS.values()))
CYCLE = LETTERS * LETTER_EVERY + HOLD_FRAMES
ONCE_FRAMES = LETTERS * LETTER_EVERY + 40


def cell(heat: int) -> tuple[str, int | None]:
    """Return the character and colour for a heat value."""
    if heat <= 0:
        return " ", None
    index = min(len(RAMP) - 1, heat * len(RAMP) // (MAX_HEAT + 1))
    return RAMP[index]


class Fire:
    """A doom-style fire whose message letters are driven hot, one by one."""

    def __init__(self, rng: random.Random) -> None:
        self.rng = rng
        self.frame = 0
        self.heat = [[0] * WIDTH for _ in range(FIRE_H)]

    def target(self, letter: int) -> int:
        """Heat a letter should have on this frame (0 when not lit yet)."""
        phase = self.frame % CYCLE
        age = phase - letter * LETTER_EVERY
        if age < 0:
            return 0
        return min(MAX_HEAT, 8 + age * 6)

    def lit_letters(self) -> int:
        """How many letters are currently catching fire."""
        return sum(1 for letter in range(LETTERS) if self.target(letter) > 0)

    def tick(self) -> None:
        """Advance the fire by one frame."""
        rng = self.rng
        targets = [self.target(letter) for letter in range(LETTERS)]
        bottom = self.heat[FIRE_H - 1]
        for x in range(WIDTH):
            bottom[x] = rng.randint(14, 30)
        for y in range(FIRE_H - 2, -1, -1):
            below = self.heat[y + 1]
            in_band = TEXT_TOP <= y < TEXT_TOP + GLYPH_H
            row = self.heat[y]
            for x in range(WIDTH):
                drift = rng.randint(-1, 1)
                source = below[min(WIDTH - 1, max(0, x + drift))]
                decay = rng.randint(0, 3)
                if in_band and (x, y) not in MESSAGE_CELLS:
                    decay += 4  # keep the background dark so the letters stand out
                row[x] = max(0, source - decay)
        for (x, y), letter in MESSAGE_CELLS.items():
            t = targets[letter]
            if t > 0:
                self.heat[y][x] = rng.randint(max(0, t - 4), t)
        self.frame += 1

    def rows(self) -> list[str]:
        """Render the flames and the log art as screen rows."""
        lines = []
        for y in range(FIRE_H):
            parts = []
            current = None
            for x in range(WIDTH):
                ch, colour = cell(self.heat[y][x])
                if colour != current:
                    parts.append(RESET if colour is None else FG % colour)
                    current = colour
                parts.append(ch)
            parts.append(RESET)
            lines.append("".join(parts))
        for text, colour in ART:
            lines.append(FG % colour + text.ljust(WIDTH)[:WIDTH] + RESET)
        return lines


def animate(fire: Fire, out, sleep=time.sleep) -> None:
    """Draw frames until Ctrl+C, then restore the cursor."""
    out.write(HIDE_CURSOR + CLEAR)
    try:
        while True:
            out.write(HOME + "\n".join(fire.rows()))
            out.flush()
            fire.tick()
            sleep(1 / FPS)
    except KeyboardInterrupt:
        pass
    finally:
        out.write(RESET + SHOW_CURSOR + "\n")
        out.flush()


def once(out) -> None:
    """Print one finished picture with the whole message lit."""
    fire = Fire(random.Random(ONCE_SEED))
    for _ in range(ONCE_FRAMES):
        fire.tick()
    out.write("\n".join(fire.rows()) + RESET + "\n")
    out.flush()


def main(argv: list[str] | None = None, out=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--once", action="store_true", help="print one picture and exit")
    args = parser.parse_args(argv)
    out = out or sys.stdout
    if args.once:
        once(out)
    else:
        animate(Fire(random.Random()), out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
