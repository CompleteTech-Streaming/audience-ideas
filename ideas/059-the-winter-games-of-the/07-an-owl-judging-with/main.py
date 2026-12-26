"""Winter Games of the Animals: Owl Judge with Score Cards."""

from __future__ import annotations

import argparse
import re
import signal
import sys
import time
from dataclasses import dataclass

WIDTH = 60
HEIGHT = 18

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"

# Palette
NAVY_BG = "\x1b[48;5;17m"
ICE_BLUE = "\x1b[96m"
WHITE = "\x1b[97m"
SILVER = "\x1b[37m"
GOLD = "\x1b[93m"
AMBER = "\x1b[33m"
BROWN = "\x1b[38;5;130m"
TAN = "\x1b[38;5;180m"
CREAM = "\x1b[38;5;223m"
PINE = "\x1b[32m"
BRIGHT_GREEN = "\x1b[92m"
RED = "\x1b[91m"
CYAN = "\x1b[36m"

CONTESTANTS: list[tuple[str, str, str]] = [
    ("Arctic Fox", "Figure Skating", "9.8"),
    ("Snow Hare", "Ski Jump", "10.0"),
    ("Polar Bear", "Ice Dance", "9.5"),
    ("River Otter", "Halfpipe", "9.9"),
    ("Pine Marten", "Slalom", "8.7"),
]

# Deterministic snowflake positions (col, row, speed, char)
SNOWFLAKES: list[tuple[int, int, int, str]] = [
    (2, 1, 1, "*"),
    (7, 4, 2, "."),
    (12, 2, 1, "+"),
    (17, 7, 1, "."),
    (22, 1, 2, "*"),
    (41, 2, 1, "."),
    (46, 5, 2, "*"),
    (51, 1, 1, "+"),
    (55, 4, 1, "."),
    (58, 7, 2, "*"),
    (4, 9, 1, "."),
    (14, 11, 2, "*"),
    (48, 10, 1, "."),
    (56, 12, 1, "+"),
]


@dataclass(frozen=True)
class SceneState:
    """State of a single animation frame."""

    contestant: str
    event: str
    score: str
    phase: str  # "watch", "think", "raise", "reveal"
    tick: int = 0
    look: int = 0  # -1 left, 0 center, 1 right
    blink: bool = False


def visible_len(text: str) -> int:
    """Return the printable column width of text without ANSI escapes."""
    return len(ANSI_RE.sub("", text))


def _place_on_canvas(canvas: list[list[tuple[str, str]]], row: int, col: int, text: str, color: str) -> None:
    """Write colored characters onto a 2D character/color grid."""
    if not (0 <= row < HEIGHT):
        return
    for idx, ch in enumerate(text):
        c = col + idx
        if 0 <= c < WIDTH:
            canvas[row][c] = (ch, color)


def _render_canvas(canvas: list[list[tuple[str, str]]]) -> str:
    """Convert the 2D grid into ANSI-colored lines."""
    lines: list[str] = []
    for row in canvas:
        parts: list[str] = []
        last_color = ""
        for ch, color in row:
            if color != last_color:
                if last_color:
                    parts.append(RESET)
                if color:
                    parts.append(color)
                last_color = color
            parts.append(ch)
        if last_color:
            parts.append(RESET)
        lines.append("".join(parts))
    return "\n".join(lines)


def _build_eyes(state: SceneState) -> tuple[str, str]:
    """Return (eyebrow_line, eyes_line) for the owl's expression."""
    if state.blink:
        return "  \\___/ \\___/  ", "  ( - ) ( - )  "
    if state.phase == "think":
        return "  \\___/ \\___/  ", "  ( ~ ) ( ~ )  "
    if state.look < 0:
        return "  \\___/ \\___/  ", "  (o  ) (o  )  "
    if state.look > 0:
        return "  \\___/ \\___/  ", "  (  o) (  o)  "
    if state.phase == "reveal" and state.score == "10.0":
        return "  \\^^^/ \\^^^/  ", "  ( * ) ( * )  "
    return "  \\___/ \\___/  ", "  ( O ) ( O )  "


def build_frame(state: SceneState) -> str:
    """Render a 60x18 frame of the owl judge with score cards."""
    canvas: list[list[tuple[str, str]]] = [[(" ", "") for _ in range(WIDTH)] for _ in range(HEIGHT)]

    # 1. Header banner (rows 0..2)
    _place_on_canvas(canvas, 0, 0, "+" + "=" * (WIDTH - 2) + "+", ICE_BLUE + BOLD)
    title = " * WINTER GAMES OF THE ANIMALS *  JUDGING BOOTH "
    title_col = max(1, (WIDTH - len(title)) // 2)
    _place_on_canvas(canvas, 1, 0, "|", ICE_BLUE + BOLD)
    _place_on_canvas(canvas, 1, title_col, title, GOLD + BOLD)
    _place_on_canvas(canvas, 1, WIDTH - 1, "|", ICE_BLUE + BOLD)
    _place_on_canvas(canvas, 2, 0, "+" + "=" * (WIDTH - 2) + "+", ICE_BLUE + BOLD)

    # 2. Falling snow in sky (rows 3..13)
    for sx, sy, speed, ch in SNOWFLAKES:
        y = 3 + ((sy + state.tick * speed) % 11)
        x = (sx + (state.tick // 3 if speed == 1 else 0)) % WIDTH
        _place_on_canvas(canvas, y, x, ch, WHITE if ch == "*" else SILVER + DIM)

    # 3. Snow-dusted pine trees on left & right flanks (rows 9..14)
    tree_rows = [
        (9, "  /\\  ", WHITE + BOLD),
        (10, " /..\\ ", PINE),
        (11, "/....\\", PINE),
        (12, " /..\\ ", PINE),
        (13, "/____\\", PINE),
        (14, "  ||  ", BROWN),
    ]
    for r, art, color in tree_rows:
        _place_on_canvas(canvas, r, 1, art, color)
        _place_on_canvas(canvas, r, WIDTH - 7, art, color)

    # 4. Owl Judge centered around col 18..34 (rows 4..12)
    owl_col = 18
    brows, eyes = _build_eyes(state)
    _place_on_canvas(canvas, 4, owl_col, " ,___,     ,___, ", BROWN + BOLD)
    _place_on_canvas(canvas, 5, owl_col, " \\   \\_____/   / ", BROWN + BOLD)
    _place_on_canvas(canvas, 6, owl_col, " /" + brows + "\\", TAN)
    _place_on_canvas(canvas, 7, owl_col, "|" + eyes + "|", WHITE + BOLD)
    _place_on_canvas(canvas, 8, owl_col, " \\     \\_/     / ", TAN)
    _place_on_canvas(canvas, 8, owl_col + 7, "\\_/", GOLD + BOLD)
    _place_on_canvas(canvas, 9, owl_col, " /  .-'''''-.  \\ ", BROWN)
    _place_on_canvas(canvas, 10, owl_col, "/  /  ^   ^  \\  \\", CREAM)
    _place_on_canvas(canvas, 11, owl_col, "\\  \\   ^ ^   /  /", CREAM)
    _place_on_canvas(canvas, 12, owl_col, " \\__\\_______/__/ ", BROWN)

    # Owl wing & Score Card (right side, cols 35..50)
    card_col = 38
    if state.phase == "watch":
        _place_on_canvas(canvas, 10, owl_col + 17, "\\", BROWN + BOLD)
        _place_on_canvas(canvas, 11, owl_col + 18, "\\", BROWN + BOLD)
        _place_on_canvas(canvas, 5, card_col, "Watching...", SILVER + DIM)
    elif state.phase == "think":
        _place_on_canvas(canvas, 10, owl_col + 17, "\\", BROWN + BOLD)
        _place_on_canvas(canvas, 5, card_col, "Hmm... ( ? )", GOLD)
    elif state.phase == "raise":
        _place_on_canvas(canvas, 9, owl_col + 17, "_/", BROWN + BOLD)
        _place_on_canvas(canvas, 8, card_col, ".-------.", WHITE + BOLD)
        _place_on_canvas(canvas, 9, card_col, "|  ...  |", GOLD + BOLD)
        _place_on_canvas(canvas, 10, card_col, "'-------'", WHITE + BOLD)
    elif state.phase == "reveal":
        _place_on_canvas(canvas, 9, owl_col + 17, "__/", BROWN + BOLD)
        _place_on_canvas(canvas, 10, owl_col + 17, "_/", BROWN + BOLD)
        is_perfect = state.score == "10.0"
        border_color = GOLD + BOLD if is_perfect else ICE_BLUE + BOLD
        score_color = GOLD + BOLD if is_perfect else BRIGHT_GREEN + BOLD
        score_txt = state.score.center(7)
        _place_on_canvas(canvas, 5, card_col, "+-------+", border_color)
        _place_on_canvas(canvas, 6, card_col, "| SCORE |", SILVER)
        _place_on_canvas(canvas, 7, card_col, "|" + score_txt + "|", score_color)
        _place_on_canvas(canvas, 8, card_col, "|  ***  |" if is_perfect else "|  ---  |", GOLD if is_perfect else ICE_BLUE)
        _place_on_canvas(canvas, 9, card_col, "+-------+", border_color)
        _place_on_canvas(canvas, 10, card_col + 4, "|", BROWN + BOLD)
        _place_on_canvas(canvas, 11, card_col + 4, "|", BROWN + BOLD)
        _place_on_canvas(canvas, 12, card_col + 4, "|", BROWN + BOLD)
        if is_perfect:
            spark = "*" if state.tick % 2 == 0 else "+"
            _place_on_canvas(canvas, 4, card_col + 1, spark, GOLD + BOLD)
            _place_on_canvas(canvas, 4, card_col + 7, spark, GOLD + BOLD)
            _place_on_canvas(canvas, 6, card_col + 10, "HOOT!", GOLD + BOLD)
        else:
            _place_on_canvas(canvas, 6, card_col + 10, "Hoot!", CYAN + BOLD)

    # 5. Snowy Judging Desk (rows 13..15)
    _place_on_canvas(canvas, 13, 12, "~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~", WHITE + BOLD)
    _place_on_canvas(canvas, 14, 12, "|  [*]  OWL JUDGE   *   SCOREBOARD |", BROWN + BOLD)
    _place_on_canvas(canvas, 14, 15, "[*]", GOLD + BOLD)
    _place_on_canvas(canvas, 15, 12, "+==================================+", AMBER)

    # 6. Snowy ground & Contestant Ticker (rows 16..17)
    _place_on_canvas(canvas, 16, 0, "_.-~-._.-~-._.-~-._.-~-._.-~-._.-~-._.-~-._.-~-._.-~-._.-~-.", WHITE)
    status = f" {state.event}: {state.contestant}  |  Ctrl+C to exit "
    if state.phase == "reveal":
        status = f" {state.event}: {state.contestant} -> {state.score} pts! "
    _place_on_canvas(canvas, 17, 0, status.center(WIDTH), ICE_BLUE + BOLD)

    return _render_canvas(canvas)


def default_once_state() -> SceneState:
    """Return the showcase state used for --once."""
    contestant, event, score = CONTESTANTS[1]  # Snow Hare, Ski Jump, 10.0
    return SceneState(
        contestant=contestant,
        event=event,
        score=score,
        phase="reveal",
        tick=2,
        look=0,
        blink=False,
    )


def frame_sequence() -> list[SceneState]:
    """Generate the cycle of animation states across all contestants."""
    states: list[SceneState] = []
    tick = 0
    for contestant, event, score in CONTESTANTS:
        # Watch left, center, right
        for look in (-1, 0, 1, 0):
            states.append(SceneState(contestant, event, score, "watch", tick=tick, look=look, blink=(tick % 7 == 6)))
            tick += 1
        # Think
        for _ in range(3):
            states.append(SceneState(contestant, event, score, "think", tick=tick, look=0, blink=(tick % 5 == 4)))
            tick += 1
        # Raise card
        for _ in range(2):
            states.append(SceneState(contestant, event, score, "raise", tick=tick, look=0))
            tick += 1
        # Reveal score card
        for _ in range(6):
            states.append(SceneState(contestant, event, score, "reveal", tick=tick, look=0))
            tick += 1
    return states


def run_once(stream=None) -> None:
    """Print a single finished frame in colour and return."""
    out = stream or sys.stdout
    out.write(build_frame(default_once_state()) + "\n")
    out.flush()


def run_animation(delay: float = 0.25) -> None:
    """Run the endless terminal animation until Ctrl+C."""
    running = True

    def _handle_sigint(_signum, _frame) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, _handle_sigint)
    states = frame_sequence()
    idx = 0

    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    try:
        while running:
            frame = build_frame(states[idx % len(states)])
            sys.stdout.write("\x1b[H" + frame)
            sys.stdout.flush()
            idx += 1
            time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + "\x1b[?25h\n")
        sys.stdout.flush()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(description="Winter Games of the Animals: Owl Judge")
    parser.add_argument("--once", action="store_true", help="Print one frame and exit.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    args = parse_args(argv)
    if args.once:
        run_once()
        return 0
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
