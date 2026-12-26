#!/usr/bin/env python3
"""FFmpeg GPU command builder for the AI Video Lab (60x18 terminal UI)."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import re
import select
import sys
import termios
import time
import tty

WIDTH = 60
HEIGHT = 18

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"
CYAN = "\x1b[36m"
GREEN = "\x1b[32m"
YELLOW = "\x1b[33m"
MAGENTA = "\x1b[35m"
BLUE = "\x1b[34m"
WHITE = "\x1b[97m"
BG_BLUE = "\x1b[44m"
BG_DARK = "\x1b[100m"

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


@dataclass(frozen=True)
class CropPreset:
    label: str
    raw_w: int
    raw_h: int
    raw_x: int
    raw_y: int


@dataclass(frozen=True)
class SizePreset:
    label: str
    raw_w: int
    raw_h: int


@dataclass(frozen=True)
class CodecPreset:
    label: str
    codec: str
    quality_flag: str
    quality_val: str
    note: str


CROPS: tuple[CropPreset, ...] = (
    CropPreset("16:9", 1920, 1080, 0, 0),
    CropPreset("1:1", 1081, 1081, 421, 0),
    CropPreset("9:16", 607, 1080, 657, 0),
)

SIZES: tuple[SizePreset, ...] = (
    SizePreset("1080p", 1920, 1080),
    SizePreset("720p", 1281, 721),
    SizePreset("480p", 853, 481),
)

CODECS: tuple[CodecPreset, ...] = (
    CodecPreset("H.264", "h264_vaapi", "-qp", "22", "H.264 GPU encoder (fast)"),
    CodecPreset("HEVC", "hevc_vaapi", "-qp", "24", "H.265 GPU encoder (compact)"),
    CodecPreset("AV1", "av1_vaapi", "-qp", "28", "AV1 GPU encoder (high ratio)"),
)


def round_even(value: int) -> int:
    """Round an integer dimension to a positive even number (min 2)."""
    if value <= 2:
        return 2
    return value - (value % 2)


def round_even_offset(value: int) -> int:
    """Round a non-negative crop offset down to an even number."""
    if value <= 0:
        return 0
    return value - (value % 2)


def visible_len(text: str) -> int:
    """Return printable character length ignoring ANSI escape sequences."""
    return len(ANSI_RE.sub("", text))


def pad_ansi(text: str, width: int) -> str:
    """Pad or trim a string with ANSI codes to exact visible width."""
    vis = visible_len(text)
    if vis == width:
        return text
    if vis < width:
        return text + " " * (width - vis)
    # Trim visible characters while preserving reset at end.
    out: list[str] = []
    count = 0
    i = 0
    while i < len(text) and count < width:
        if text[i] == "\x1b":
            m = ANSI_RE.match(text, i)
            if m:
                out.append(m.group(0))
                i = m.end()
                continue
        out.append(text[i])
        count += 1
        i += 1
    out.append(RESET)
    return "".join(out)


def box_line(inner: str, border_color: str = CYAN) -> str:
    """Wrap inner content (58 visible chars) in left/right box borders."""
    content = pad_ansi(inner, WIDTH - 2)
    return f"{border_color}│{RESET}{content}{border_color}│{RESET}"


def format_dim_pair(raw_w: int, raw_h: int) -> tuple[int, int, str]:
    """Return even-rounded (w, h) and a compact display note if rounded."""
    ew, eh = round_even(raw_w), round_even(raw_h)
    if ew != raw_w or eh != raw_h:
        return ew, eh, f"{raw_w}x{raw_h}→{ew}x{eh}"
    return ew, eh, f"{ew}x{eh}"


def build_command(
    crop_idx: int, size_idx: int, codec_idx: int
) -> tuple[list[str], list[tuple[str, str]]]:
    """Build the GPU FFmpeg command lines and option explanations."""
    crop = CROPS[crop_idx % len(CROPS)]
    size = SIZES[size_idx % len(SIZES)]
    codec = CODECS[codec_idx % len(CODECS)]

    cw, ch = round_even(crop.raw_w), round_even(crop.raw_h)
    cx, cy = round_even_offset(crop.raw_x), round_even_offset(crop.raw_y)
    sw, sh = round_even(size.raw_w), round_even(size.raw_h)

    vf_str = f"crop={cw}:{ch}:{cx}:{cy},scale={sw}:{sh}"

    cmd_lines = [
        f"{GREEN}ffmpeg{RESET} {YELLOW}-hwaccel{RESET} vaapi {YELLOW}-i{RESET} in.mp4 \\",
        f"  {YELLOW}-vf{RESET} {MAGENTA}\"{vf_str}\"{RESET} \\",
        f"  {YELLOW}-c:v{RESET} {CYAN}{codec.codec}{RESET} {YELLOW}{codec.quality_flag}{RESET} {codec.quality_val} {YELLOW}-c:a{RESET} copy out.mp4",
    ]

    crop_note = (
        f"cut {cw}x{ch} (even from {crop.raw_w}x{crop.raw_h})"
        if (cw, ch) != (crop.raw_w, crop.raw_h)
        else f"cut {cw}x{ch} at ({cx},{cy}), even-aligned"
    )
    scale_note = (
        f"resize {sw}x{sh} (even from {size.raw_w}x{size.raw_h})"
        if (sw, sh) != (size.raw_w, size.raw_h)
        else f"resize {sw}x{sh} (already even)"
    )

    explanations = [
        ("-hwaccel vaapi", "decode & filter frames on GPU"),
        ("-i in.mp4", "source video for AI lab pipeline"),
        ("crop=W:H:X:Y", crop_note),
        ("scale=W:H", scale_note),
        (f"-c:v {codec.codec}", codec.note),
        (f"{codec.quality_flag} {codec.quality_val}", "constant quality (lower=sharper)"),
        ("-c:a copy", "keep audio stream without re-encode"),
        ("out.mp4", "output file (command not executed)"),
    ]
    return cmd_lines, explanations


def render_menu_row(
    label: str,
    items: list[str],
    selected: int,
    active_row: bool,
    detail: str = "",
) -> str:
    """Render one 58-char inner menu row with highlighted selection."""
    row_tag = f"{BOLD}{YELLOW}▶{RESET}" if active_row else " "
    parts = [f"{row_tag}{BOLD}{WHITE}{label:<5}{RESET}"]
    for idx, text in enumerate(items):
        if idx == selected:
            parts.append(f"{BG_BLUE}{BOLD}{WHITE}[{text}]{RESET}")
        else:
            parts.append(f"{DIM} {text} {RESET}")
    if detail:
        left = pad_ansi(" ".join(parts), 30)
        return box_line(f"{left} {CYAN}{detail}{RESET}")
    return box_line(" ".join(parts))


def render_frame(
    crop_idx: int,
    size_idx: int,
    codec_idx: int,
    active_row: int = 0,
    tick: int = 0,
    auto_mode: bool = True,
    once: bool = False,
) -> str:
    """Render the full 60x18 terminal frame."""
    cw, ch, crop_note = format_dim_pair(CROPS[crop_idx].raw_w, CROPS[crop_idx].raw_h)
    sw, sh, size_note = format_dim_pair(SIZES[size_idx].raw_w, SIZES[size_idx].raw_h)
    _ = (cw, ch, sw, sh)

    pulse = "●" if (tick % 2 == 0) else "○"
    if once:
        mode_tag = "EVEN-SAFE"
    elif auto_mode:
        mode_tag = f"AUTO {pulse}"
    else:
        mode_tag = "MANUAL"
    header_title = f" AI VIDEO LAB :: GPU FFMPEG BUILDER [{mode_tag}] "
    header_fill = "─" * max(0, WIDTH - 3 - len(header_title))
    top_border = (
        f"{CYAN}╭─{BOLD}{WHITE}{header_title}{RESET}{CYAN}{header_fill}╮{RESET}"
    )

    crop_items = [c.label for c in CROPS]
    size_items = [s.label for s in SIZES]
    codec_items = [c.label for c in CODECS]

    row_crop = render_menu_row("CROP", crop_items, crop_idx, active_row == 0, crop_note)
    row_size = render_menu_row("SIZE", size_items, size_idx, active_row == 1, size_note)
    row_codec = render_menu_row(
        "CODEC", codec_items, codec_idx, active_row == 2, CODECS[codec_idx].codec
    )

    cmd_title = "─ FINISHED GPU COMMAND (PREVIEW ONLY) "
    cmd_sep = (
        f"{CYAN}├{BOLD}{GREEN}{cmd_title}{RESET}{CYAN}"
        + "─" * (WIDTH - 2 - len(cmd_title))
        + f"┤{RESET}"
    )

    cmd_lines, explanations = build_command(crop_idx, size_idx, codec_idx)
    cmd_rows = [box_line(" " + line) for line in cmd_lines]

    guide_title = "─ OPTION GUIDE (EVEN-ROUNDED) "
    guide_sep = (
        f"{CYAN}├{BOLD}{YELLOW}{guide_title}{RESET}{CYAN}"
        + "─" * (WIDTH - 2 - len(guide_title))
        + f"┤{RESET}"
    )

    guide_rows: list[str] = []
    for opt, desc in explanations:
        line = f" {BOLD}{CYAN}{opt:<16}{RESET} {WHITE}{desc}{RESET}"
        guide_rows.append(box_line(line))

    footer_text = " ↑↓ row  ←→ pick  [A] auto  [Q/Ctrl+C] quit "
    footer_fill = "─" * max(0, WIDTH - 3 - len(footer_text))
    bottom_border = (
        f"{CYAN}╰─{DIM}{WHITE}{footer_text}{RESET}{CYAN}{footer_fill}╯{RESET}"
    )

    lines = [
        top_border,
        row_crop,
        row_size,
        row_codec,
        cmd_sep,
        *cmd_rows,
        guide_sep,
        *guide_rows,
        bottom_border,
    ]
    return "\n".join(lines[:HEIGHT])


def read_key_nonblocking(timeout: float) -> str | None:
    """Read a single keypress or arrow sequence within timeout seconds."""
    if not sys.stdin.isatty():
        time.sleep(timeout)
        return None
    ready, _, _ = select.select([sys.stdin], [], [], timeout)
    if not ready:
        return None
    ch = sys.stdin.read(1)
    if ch == "\x1b":
        # Check for arrow key escape sequence.
        if select.select([sys.stdin], [], [], 0.02)[0]:
            ch2 = sys.stdin.read(1)
            if ch2 == "[" and select.select([sys.stdin], [], [], 0.02)[0]:
                ch3 = sys.stdin.read(1)
                return f"\x1b[{ch3}"
        return "ESC"
    return ch


def run_interactive() -> None:
    """Run the animated interactive menu until Q or Ctrl+C."""
    crop_idx = 1
    size_idx = 1
    codec_idx = 1
    active_row = 0
    auto_mode = True
    tick = 0

    is_tty = sys.stdin.isatty() and sys.stdout.isatty()
    old_term = termios.tcgetattr(sys.stdin) if is_tty else None

    try:
        if is_tty:
            tty.setcbreak(sys.stdin.fileno())
            sys.stdout.write("\x1b[?1049h\x1b[?25l")
        sys.stdout.write("\x1b[2J\x1b[H")
        sys.stdout.flush()

        while True:
            frame = render_frame(
                crop_idx, size_idx, codec_idx, active_row, tick, auto_mode
            )
            sys.stdout.write("\x1b[H" + frame)
            sys.stdout.flush()

            key = read_key_nonblocking(0.6)
            if key in ("q", "Q", "\x03"):
                break
            elif key in ("a", "A"):
                auto_mode = not auto_mode
            elif key == "\x1b[A":  # Up
                auto_mode = False
                active_row = (active_row - 1) % 3
            elif key in ("\x1b[B", "\t", " "):  # Down / Tab / Space
                auto_mode = False
                active_row = (active_row + 1) % 3
            elif key in ("\x1b[C", "l", "L"):  # Right
                auto_mode = False
                if active_row == 0:
                    crop_idx = (crop_idx + 1) % len(CROPS)
                elif active_row == 1:
                    size_idx = (size_idx + 1) % len(SIZES)
                else:
                    codec_idx = (codec_idx + 1) % len(CODECS)
            elif key in ("\x1b[D", "h", "H"):  # Left
                auto_mode = False
                if active_row == 0:
                    crop_idx = (crop_idx - 1) % len(CROPS)
                elif active_row == 1:
                    size_idx = (size_idx - 1) % len(SIZES)
                else:
                    codec_idx = (codec_idx - 1) % len(CODECS)
            elif key in ("1", "2", "3"):
                auto_mode = False
                idx = int(key) - 1
                if active_row == 0:
                    crop_idx = idx
                elif active_row == 1:
                    size_idx = idx
                else:
                    codec_idx = idx

            tick += 1
            if auto_mode and tick % 3 == 0:
                step = (tick // 3) % 3
                active_row = step
                if step == 0:
                    crop_idx = (crop_idx + 1) % len(CROPS)
                elif step == 1:
                    size_idx = (size_idx + 1) % len(SIZES)
                else:
                    codec_idx = (codec_idx + 1) % len(CODECS)
    finally:
        if old_term is not None:
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, old_term)
        if is_tty:
            sys.stdout.write("\x1b[?25h\x1b[?1049l")
        else:
            sys.stdout.write("\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """Entry point for CLI."""
    parser = argparse.ArgumentParser(
        description="FFmpeg GPU command builder for AI Video Lab."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one 60x18 colour frame and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        print(
            render_frame(
                crop_idx=1, size_idx=1, codec_idx=1, active_row=1, tick=0, once=True
            )
        )
        return 0

    try:
        run_interactive()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
