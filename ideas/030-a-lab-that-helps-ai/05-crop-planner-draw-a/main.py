"""Crop planner: draw a box on a frame and convert it into even, in-frame crop values."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import math
import signal
import sys
import time

FRAME_W = 1920
FRAME_H = 1080
CANVAS_W = 36
CANVAS_H = 11
PANEL_W = 22
SCREEN_W = 60

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"
CYAN = "\x1b[36m"
BRIGHT_CYAN = "\x1b[96m"
GREEN = "\x1b[32m"
BRIGHT_GREEN = "\x1b[92m"
YELLOW = "\x1b[33m"
BRIGHT_YELLOW = "\x1b[93m"
MAGENTA = "\x1b[95m"
BLUE = "\x1b[34m"
WHITE = "\x1b[97m"
GRAY = "\x1b[90m"


@dataclass(frozen=True)
class CropResult:
    """Validated crop margins and resulting box inside a video frame."""

    top: int
    bottom: int
    left: int
    right: int
    x1: int
    y1: int
    x2: int
    y2: int
    out_w: int
    out_h: int
    clamped: bool
    snapped: bool


def _snap_axis(c1: int, c2: int, limit: int) -> tuple[int, int]:
    """Return even (start_margin, end_margin) inside [0, limit] with >=2px span."""
    start = max(0, (c1 // 2) * 2)
    end = max(0, ((limit - c2) // 2) * 2)
    while limit - start - end < 2:
        if end >= start and end >= 2:
            end -= 2
        elif start >= 2:
            start -= 2
        else:
            break
    return start, end


def compute_crop(
    x1: int,
    y1: int,
    x2: int,
    y2: int,
    frame_w: int = FRAME_W,
    frame_h: int = FRAME_H,
) -> CropResult:
    """Convert a raw box (x1, y1, x2, y2) into even, in-frame crop margins."""
    if frame_w < 2 or frame_h < 2:
        raise ValueError("Frame dimensions must be at least 2x2")

    rx1, rx2 = (x1, x2) if x1 <= x2 else (x2, x1)
    ry1, ry2 = (y1, y2) if y1 <= y2 else (y2, y1)

    clamped = rx1 < 0 or ry1 < 0 or rx2 > frame_w or ry2 > frame_h

    cx1 = max(0, min(frame_w, rx1))
    cx2 = max(0, min(frame_w, rx2))
    cy1 = max(0, min(frame_h, ry1))
    cy2 = max(0, min(frame_h, ry2))

    left, right = _snap_axis(cx1, cx2, frame_w)
    top, bottom = _snap_axis(cy1, cy2, frame_h)

    sx1 = left
    sy1 = top
    sx2 = frame_w - right
    sy2 = frame_h - bottom
    snapped = (sx1, sy1, sx2, sy2) != (cx1, cy1, cx2, cy2)

    return CropResult(
        top=top,
        bottom=bottom,
        left=left,
        right=right,
        x1=sx1,
        y1=sy1,
        x2=sx2,
        y2=sy2,
        out_w=sx2 - sx1,
        out_h=sy2 - sy1,
        clamped=clamped,
        snapped=snapped,
    )


def pixel_to_grid(
    crop: CropResult,
    frame_w: int = FRAME_W,
    frame_h: int = FRAME_H,
    grid_w: int = CANVAS_W,
    grid_h: int = CANVAS_H,
) -> tuple[int, int, int, int]:
    """Map pixel box coordinates onto the terminal preview grid."""
    gx1 = round(crop.x1 / frame_w * (grid_w - 1))
    gy1 = round(crop.y1 / frame_h * (grid_h - 1))
    gx2 = round(crop.x2 / frame_w * (grid_w - 1))
    gy2 = round(crop.y2 / frame_h * (grid_h - 1))

    gx1 = max(0, min(grid_w - 3, gx1))
    gy1 = max(0, min(grid_h - 3, gy1))
    gx2 = max(gx1 + 2, min(grid_w - 1, gx2))
    gy2 = max(gy1 + 2, min(grid_h - 1, gy2))
    return gx1, gy1, gx2, gy2


def _paint(text: str, code: str, use_color: bool) -> str:
    """Wrap text in an ANSI SGR sequence when color is enabled."""
    if not use_color or not code:
        return text
    return f"{code}{text}{RESET}"


def _build_scene(tick: int) -> list[list[str]]:
    """Build a friendly 36x11 video scene with sun, hills, and a moving drone."""
    grid = [[" " for _ in range(CANVAS_W)] for _ in range(CANVAS_H)]

    # Sun in upper-left sky
    sky_marks = [(2, 1, "*"), (3, 1, "O"), (4, 1, "*"), (29, 1, "."), (14, 2, ".")]
    for x, y, ch in sky_marks:
        grid[y][x] = ch

    # Moving drone / subject around center-left
    dx = 12 + round(3 * math.sin(tick * 0.35))
    dy = 4 + round(1 * math.cos(tick * 0.5))
    drone = [
        (dx - 2, dy - 1, "-"),
        (dx - 1, dy - 1, "o"),
        (dx + 1, dy - 1, "o"),
        (dx + 2, dy - 1, "-"),
        (dx - 1, dy, "["),
        (dx, dy, "@"),
        (dx + 1, dy, "]"),
        (dx, dy + 1, "v"),
    ]
    for x, y, ch in drone:
        if 0 <= x < CANVAS_W and 0 <= y < CANVAS_H:
            grid[y][x] = ch

    # Rolling hills along the bottom
    horizon = "____/\\______/\\________/\\____________"
    ground = "  ..    ^^      ..  ^^    ..    ^^  "
    for x in range(CANVAS_W):
        grid[CANVAS_H - 2][x] = horizon[x]
        grid[CANVAS_H - 1][x] = ground[x]

    return grid


def _render_canvas_rows(
    crop: CropResult,
    frame_w: int,
    frame_h: int,
    tick: int,
    use_color: bool,
) -> list[str]:
    """Render the 11 inner rows of the 36x11 video preview canvas."""
    gx1, gy1, gx2, gy2 = pixel_to_grid(crop, frame_w, frame_h, CANVAS_W, CANVAS_H)
    scene = _build_scene(tick)
    rows: list[str] = []

    for y in range(CANVAS_H):
        chars: list[str] = []
        for x in range(CANVAS_W):
            on_top = y == gy1 and gx1 < x < gx2
            on_bot = y == gy2 and gx1 < x < gx2
            on_left = x == gx1 and gy1 < y < gy2
            on_right = x == gx2 and gy1 < y < gy2
            inside = gx1 < x < gx2 and gy1 < y < gy2

            if x == gx1 and y == gy1:
                chars.append(_paint("┏", BOLD + BRIGHT_CYAN, use_color))
            elif x == gx2 and y == gy1:
                chars.append(_paint("┓", BOLD + BRIGHT_CYAN, use_color))
            elif x == gx1 and y == gy2:
                chars.append(_paint("┗", BOLD + BRIGHT_CYAN, use_color))
            elif x == gx2 and y == gy2:
                chars.append(_paint("┛", BOLD + BRIGHT_CYAN, use_color))
            elif on_top or on_bot:
                chars.append(_paint("━", BRIGHT_CYAN, use_color))
            elif on_left or on_right:
                chars.append(_paint("┃", BRIGHT_CYAN, use_color))
            elif inside:
                ch = scene[y][x]
                if ch in ("@", "[", "]", "o", "v", "-"):
                    chars.append(_paint(ch, BOLD + BRIGHT_YELLOW, use_color))
                elif ch in ("*", "O"):
                    chars.append(_paint(ch, YELLOW, use_color))
                elif ch in ("/", "\\", "_", "^"):
                    chars.append(_paint(ch, GREEN, use_color))
                else:
                    chars.append(_paint(ch, WHITE, use_color))
            else:
                ch = scene[y][x]
                chars.append(_paint("·" if ch == " " else ch, DIM + GRAY, use_color))
        rows.append("".join(chars))
    return rows


def _pad_panel_line(text: str, width: int = 20) -> str:
    """Pad or truncate plain text to exact width inside the right panel."""
    return text[:width].ljust(width)


def render_frame(
    raw_box: tuple[int, int, int, int],
    scene_name: str = "Drone Focus",
    frame_w: int = FRAME_W,
    frame_h: int = FRAME_H,
    tick: int = 0,
    use_color: bool = True,
) -> str:
    """Render one complete 60x17 Crop Planner screen."""
    crop = compute_crop(*raw_box, frame_w=frame_w, frame_h=frame_h)
    canvas_rows = _render_canvas_rows(crop, frame_w, frame_h, tick, use_color)

    rx1, ry1, rx2, ry2 = raw_box
    if crop.clamped and crop.snapped:
        state_text = "CLAMPED + EVEN"
        state_color = BRIGHT_YELLOW
    elif crop.clamped:
        state_text = "CLAMPED IN"
        state_color = BRIGHT_YELLOW
    elif crop.snapped:
        state_text = "SNAPPED EVEN"
        state_color = BRIGHT_CYAN
    else:
        state_text = "EXACT EVEN"
        state_color = BRIGHT_GREEN

    panel_rows = [
        _paint(_pad_panel_line(f"Raw: ({rx1},{ry1})"), WHITE, use_color),
        _paint(_pad_panel_line(f"  -> ({rx2},{ry2})"), WHITE, use_color),
        _paint(_pad_panel_line(f"Fix: {state_text}"), state_color, use_color),
        _pad_panel_line(""),
        _paint(_pad_panel_line(f"Top:    {crop.top:4d} px"), BRIGHT_CYAN, use_color),
        _paint(_pad_panel_line(f"Bottom: {crop.bottom:4d} px"), BRIGHT_CYAN, use_color),
        _paint(_pad_panel_line(f"Left:   {crop.left:4d} px"), BRIGHT_CYAN, use_color),
        _paint(_pad_panel_line(f"Right:  {crop.right:4d} px"), BRIGHT_CYAN, use_color),
        _pad_panel_line(""),
        _paint(_pad_panel_line(f"Out: {crop.out_w:4d}x{crop.out_h:<4d}"), BOLD + WHITE, use_color),
        _paint(_pad_panel_line("Parity: ALL EVEN OK"), BRIGHT_GREEN, use_color),
    ]

    header_left = "┌─ VIDEO AI LAB · CROP PLANNER "
    header_right = f" {frame_w}x{frame_h} ─┐"
    header_fill = "─" * (SCREEN_W - len(header_left) - len(header_right))
    header = _paint(header_left + header_fill + header_right, BOLD + BLUE, use_color)

    sub_left = "┌─ FRAME PREVIEW " + "─" * 20 + "┐"
    sub_right = "┌─ CROP VALUES ──────┐"
    sub_header = _paint(sub_left, CYAN, use_color) + _paint(sub_right, MAGENTA, use_color)

    body_lines: list[str] = []
    for c_row, p_row in zip(canvas_rows, panel_rows):
        left_b = _paint("│", CYAN, use_color)
        right_b = _paint("│", MAGENTA, use_color)
        body_lines.append(f"{left_b}{c_row}{left_b}{right_b}{p_row}{right_b}")

    sub_foot = (
        _paint("└" + "─" * 36 + "┘", CYAN, use_color)
        + _paint("└" + "─" * 20 + "┘", MAGENTA, use_color)
    )

    preset_str = f" [●] {scene_name:<14}"
    ffmpeg_str = f"crop={crop.out_w}:{crop.out_h}:{crop.left}:{crop.top}"
    bar_inner = f"{preset_str} │ {ffmpeg_str:<21} │ Ctrl+C quit"
    bar_inner = bar_inner[: SCREEN_W - 2].ljust(SCREEN_W - 2)
    foot_top = _paint("┌" + "─" * (SCREEN_W - 2) + "┐", BLUE, use_color)
    foot_mid = (
        _paint("│", BLUE, use_color)
        + _paint(bar_inner, WHITE, use_color)
        + _paint("│", BLUE, use_color)
    )
    foot_bot = _paint("└" + "─" * (SCREEN_W - 2) + "┘", BLUE, use_color)

    lines = [header, sub_header, *body_lines, sub_foot, foot_top, foot_mid, foot_bot]
    return "\n".join(lines)


def _animation_step(tick: int) -> tuple[tuple[int, int, int, int], str]:
    """Return (raw_box, scene_name) for the given animation tick."""
    phase = (tick // 18) % 4
    local = tick % 18

    if phase == 0:
        # Smooth drone tracking with odd pixel offsets that snap to even
        ox = round(80 * math.sin(local * 0.35))
        oy = round(40 * math.cos(local * 0.35))
        return (261 + ox, 155 + oy, 1143 + ox, 763 + oy), "Drone Focus"
    if phase == 1:
        # Box pushes past right/bottom edges to demonstrate clamping
        drift = local * 25
        return (981 + drift, 365 + drift // 2, 1785 + drift, 985 + drift // 2), "Clamp Guard"
    if phase == 2:
        # Odd-to-even snapping showcase
        step = local * 9
        return (101 + step, 55 + step, 703 + step, 519 + step), "Odd->Even Snap"
    # Portrait 9:16-style cut from 16:9 frame
    slide = round(240 * math.sin(local * 0.35))
    return (655 + slide, 1, 1265 + slide, 1079), "Portrait Cut"


def run_once(use_color: bool = True) -> None:
    """Print one finished Crop Planner frame and return."""
    screen = render_frame(
        raw_box=(261, 155, 1143, 763),
        scene_name="Drone Focus",
        tick=0,
        use_color=use_color,
    )
    sys.stdout.write(screen + "\n")
    sys.stdout.flush()


def run_animation() -> None:
    """Run the terminal animation until interrupted with Ctrl+C."""
    stop = False

    def _handle_signal(_signum: int, _frame: object) -> None:
        nonlocal stop
        stop = True

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    tick = 0
    try:
        while not stop:
            raw_box, scene_name = _animation_step(tick)
            frame = render_frame(raw_box=raw_box, scene_name=scene_name, tick=tick)
            sys.stdout.write("\x1b[H" + frame)
            sys.stdout.flush()
            tick += 1
            time.sleep(0.18)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[?25h\x1b[0m\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for the Crop Planner."""
    parser = argparse.ArgumentParser(description="Video AI Lab: Crop Planner")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture and exit.",
    )
    args = parser.parse_args(argv)
    if args.once:
        run_once(use_color=True)
        return 0
    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
