"""GPU Video Capability Checker for the AI Video Lab."""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path
import re
import sys
import time
from typing import Any

WIDTH = 60
HEIGHT = 18

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
CYAN = "\033[36m"
BRIGHT_CYAN = "\033[96m"
GREEN = "\033[32m"
BRIGHT_GREEN = "\033[92m"
RED = "\033[31m"
BRIGHT_RED = "\033[91m"
YELLOW = "\033[33m"
BRIGHT_YELLOW = "\033[93m"
WHITE = "\033[97m"
GRAY = "\033[90m"

HIDE_CURSOR = "\033[?25l"
SHOW_CURSOR = "\033[?25h"
HOME_CLEAR = "\033[H\033[J"
HOME = "\033[H"

ANSI_RE = re.compile(r"\033\[[0-9;]*m")


@dataclass(frozen=True)
class VideoFormat:
    """A video format specification required by the AI Video Lab."""

    label: str
    codec: str
    bit_depth: int
    width: int
    height: int
    min_vram_gb: int


@dataclass(frozen=True)
class FormatResult:
    """Decode/encode capability check result for one format."""

    fmt: VideoFormat
    decode_ok: bool
    decode_reason: str
    encode_ok: bool
    encode_reason: str
    summary_reason: str


LAB_FORMATS: tuple[VideoFormat, ...] = (
    VideoFormat("H264 8b 1080", "h264", 8, 1920, 1080, 2),
    VideoFormat("HEVC 10b 4K", "hevc", 10, 3840, 2160, 4),
    VideoFormat("VP9 10b 4K", "vp9", 10, 3840, 2160, 4),
    VideoFormat("AV1 10b 4K", "av1", 10, 3840, 2160, 6),
    VideoFormat("AV1 8b 1080", "av1", 8, 1920, 1080, 4),
    VideoFormat("LabRaw 12b", "labraw", 12, 3840, 2160, 8),
)


def visible_len(text: str) -> int:
    """Return display length of text excluding ANSI escape codes."""
    return len(ANSI_RE.sub("", text))


def pad_ansi(text: str, width: int) -> str:
    """Pad or truncate ANSI-colored text to exact visible width."""
    vis = visible_len(text)
    if vis < width:
        return text + " " * (width - vis)
    if vis == width:
        return text
    # Truncate preserving plain safety by stripping ANSI if over width
    plain = ANSI_RE.sub("", text)
    return plain[:width]


def load_profiles(path: Path | None = None) -> list[dict[str, Any]]:
    """Load GPU feature profiles from the local JSON file."""
    target = path or Path(__file__).with_name("gpu_profiles.json")
    data = json.loads(target.read_text(encoding="utf-8"))
    profiles = data.get("profiles")
    if not isinstance(profiles, list) or not profiles:
        raise ValueError("gpu_profiles.json must contain a non-empty 'profiles' list")
    return profiles


def _res_tag(width: int, height: int) -> str:
    if width >= 7680 or height >= 4320:
        return "8K"
    if width >= 3840 or height >= 2160:
        return "4K"
    if width >= 1920 or height >= 1080:
        return "1080p"
    return f"{height}p"


def _check_direction(
    profile: dict[str, Any], fmt: VideoFormat, direction: str
) -> tuple[bool, str]:
    codecs = profile.get("codecs", {})
    codec_info = codecs.get(fmt.codec)
    codec_name = fmt.codec.upper() if fmt.codec != "labraw" else "LabRaw"

    if not isinstance(codec_info, dict) or (
        not codec_info.get("decode", False) and not codec_info.get("encode", False)
    ):
        return False, f"No {codec_name} hw block"

    if not codec_info.get(direction, False):
        verb = "decode" if direction == "decode" else "encode"
        return False, f"No {codec_name} {verb} block"

    vram = int(profile.get("vram_gb", 0))
    if vram < fmt.min_vram_gb:
        return False, f"Need {fmt.min_vram_gb}GB VRAM (have {vram}GB)"

    max_w = int(profile.get("max_width", 0))
    max_h = int(profile.get("max_height", 0))
    if max_w < fmt.width or max_h < fmt.height:
        have_tag = _res_tag(max_w, max_h)
        need_tag = _res_tag(fmt.width, fmt.height)
        return False, f"Max {have_tag} (need {need_tag})"

    gpu_bits = int(profile.get("max_bit_depth", 0))
    codec_bits = int(codec_info.get("max_bit_depth", gpu_bits))
    effective_bits = min(gpu_bits, codec_bits)
    if effective_bits < fmt.bit_depth:
        return False, f"Max {effective_bits}-bit (need {fmt.bit_depth}-bit)"

    return True, "Ready for lab pipeline"


def evaluate_format(profile: dict[str, Any], fmt: VideoFormat) -> FormatResult:
    """Evaluate whether a GPU profile can decode and encode a format."""
    dec_ok, dec_reason = _check_direction(profile, fmt, "decode")
    enc_ok, enc_reason = _check_direction(profile, fmt, "encode")

    if dec_ok and enc_ok:
        summary = "Ready for lab pipeline"
    elif not dec_ok and not enc_ok:
        summary = dec_reason
    elif not enc_ok:
        summary = enc_reason
    else:
        summary = dec_reason

    return FormatResult(
        fmt=fmt,
        decode_ok=dec_ok,
        decode_reason=dec_reason,
        encode_ok=enc_ok,
        encode_reason=enc_reason,
        summary_reason=summary,
    )


def evaluate_profile(
    profile: dict[str, Any], formats: tuple[VideoFormat, ...] = LAB_FORMATS
) -> list[FormatResult]:
    """Evaluate all lab formats against a GPU profile."""
    return [evaluate_format(profile, fmt) for fmt in formats]


def _format_blocks_summary(profile: dict[str, Any]) -> str:
    codecs = profile.get("codecs", {})
    parts: list[str] = []
    for key, label in (
        ("h264", "H264"),
        ("hevc", "HEVC"),
        ("vp9", "VP9"),
        ("av1", "AV1"),
        ("labraw", "RAW"),
    ):
        info = codecs.get(key, {})
        dec = bool(info.get("decode", False))
        enc = bool(info.get("encode", False))
        if dec and enc:
            parts.append(label)
        elif dec:
            parts.append(f"{label}(d)")
        elif enc:
            parts.append(f"{label}(e)")
    return " ".join(parts) if parts else "None"


def render_frame(
    profile: dict[str, Any],
    results: list[FormatResult],
    revealed_count: int | None = None,
    profile_index: int = 0,
    profile_total: int = 1,
    spinner_idx: int = 0,
    is_once: bool = False,
) -> list[str]:
    """Render a 60x18 ANSI-colored capability checker frame."""
    if revealed_count is None:
        revealed_count = len(results)

    spinner = ("|", "/", "-", "\\")[spinner_idx % 4]
    name = str(profile.get("name", "Unknown"))
    vram = int(profile.get("vram_gb", 0))
    res = _res_tag(int(profile.get("max_width", 0)), int(profile.get("max_height", 0)))
    bits = int(profile.get("max_bit_depth", 8))
    blocks = _format_blocks_summary(profile)

    # Inner width = 58 (60 minus 2 border chars)
    top = f"{BRIGHT_CYAN}┌{'─' * 58}┐{RESET}"
    title_left = f" {BOLD}{WHITE}AI VIDEO LAB{RESET} {GRAY}·{RESET} {BRIGHT_CYAN}CAPABILITY CHECK{RESET}"
    badge = f"{BRIGHT_YELLOW}[{name} · {vram}GB]{RESET} "
    gap = 58 - visible_len(title_left) - visible_len(badge)
    row_title = (
        f"{BRIGHT_CYAN}│{RESET}"
        + pad_ansi(title_left + " " * max(1, gap) + badge, 58)
        + f"{BRIGHT_CYAN}│{RESET}"
    )

    sep_top = f"{BRIGHT_CYAN}├{'─' * 58}┤{RESET}"
    spec_text = f" {CYAN}Spec:{RESET} {WHITE}{res} {bits}b{RESET} {GRAY}│{RESET} {CYAN}HW:{RESET} {WHITE}{blocks}{RESET}"
    row_spec = f"{BRIGHT_CYAN}│{RESET}" + pad_ansi(spec_text, 58) + f"{BRIGHT_CYAN}│{RESET}"

    # Table column inner widths: 14 | 5 | 5 | 31  (+ 3 inner borders = 58)
    tbl_top = f"{BRIGHT_CYAN}├{'─' * 14}┬{'─' * 5}┬{'─' * 5}┬{'─' * 31}┤{RESET}"
    tbl_hdr = (
        f"{BRIGHT_CYAN}│{RESET}"
        + pad_ansi(f" {BOLD}{WHITE}Format{RESET}", 14)
        + f"{BRIGHT_CYAN}│{RESET}"
        + pad_ansi(f" {BOLD}{WHITE}Dec{RESET}", 5)
        + f"{BRIGHT_CYAN}│{RESET}"
        + pad_ansi(f" {BOLD}{WHITE}Enc{RESET}", 5)
        + f"{BRIGHT_CYAN}│{RESET}"
        + pad_ansi(f" {BOLD}{WHITE}Reason (when NO){RESET}", 31)
        + f"{BRIGHT_CYAN}│{RESET}"
    )
    tbl_sep = f"{BRIGHT_CYAN}├{'─' * 14}┼{'─' * 5}┼{'─' * 5}┼{'─' * 31}┤{RESET}"

    rows: list[str] = []
    dec_pass = 0
    enc_pass = 0
    for idx, res_item in enumerate(results[:6]):
        if idx < revealed_count:
            if res_item.decode_ok:
                dec_pass += 1
                dec_cell = f" {BRIGHT_GREEN}YES{RESET} "
            else:
                dec_cell = f" {BRIGHT_RED}NO{RESET}  "

            if res_item.encode_ok:
                enc_pass += 1
                enc_cell = f" {BRIGHT_GREEN}YES{RESET} "
            else:
                enc_cell = f" {BRIGHT_RED}NO{RESET}  "

            if res_item.decode_ok and res_item.encode_ok:
                reason_color = GREEN
            elif res_item.decode_ok or res_item.encode_ok:
                reason_color = YELLOW
            else:
                reason_color = RED
            reason_text = f" {reason_color}{res_item.summary_reason[:29]}{RESET}"
        elif idx == revealed_count:
            dec_cell = f" {BRIGHT_CYAN}{spinner}  {RESET} "
            enc_cell = f" {BRIGHT_CYAN}{spinner}  {RESET} "
            reason_text = f" {BRIGHT_CYAN}Probing hardware block...{RESET}"
        else:
            dec_cell = f" {GRAY}...{RESET} "
            enc_cell = f" {GRAY}...{RESET} "
            reason_text = f" {GRAY}Queued{RESET}"

        row = (
            f"{BRIGHT_CYAN}│{RESET}"
            + pad_ansi(f" {WHITE}{res_item.fmt.label}{RESET}", 14)
            + f"{BRIGHT_CYAN}│{RESET}"
            + pad_ansi(dec_cell, 5)
            + f"{BRIGHT_CYAN}│{RESET}"
            + pad_ansi(enc_cell, 5)
            + f"{BRIGHT_CYAN}│{RESET}"
            + pad_ansi(reason_text, 31)
            + f"{BRIGHT_CYAN}│{RESET}"
        )
        rows.append(row)

    tbl_bot = f"{BRIGHT_CYAN}├{'─' * 14}┴{'─' * 5}┴{'─' * 5}┴{'─' * 31}┤{RESET}"

    total_checks = len(results[:6]) * 2
    passed = dec_pass + enc_pass
    bar_width = 12
    filled = round((passed / total_checks) * bar_width) if total_checks else 0
    meter = f"{BRIGHT_GREEN}{'█' * filled}{GRAY}{'░' * (bar_width - filled)}{RESET}"
    score_line = (
        f" {CYAN}Score:{RESET} [{meter}] {WHITE}{passed}/{total_checks}{RESET}"
        f" {GRAY}│{RESET} {CYAN}Dec:{RESET} {BRIGHT_GREEN}{dec_pass}/{len(results[:6])}{RESET}"
        f" {GRAY}│{RESET} {CYAN}Enc:{RESET} {BRIGHT_YELLOW}{enc_pass}/{len(results[:6])}{RESET}"
    )
    row_score = f"{BRIGHT_CYAN}│{RESET}" + pad_ansi(score_line, 58) + f"{BRIGHT_CYAN}│{RESET}"

    tip = str(profile.get("tip", "Check hardware blocks before batch encoding."))
    tip_line = f" {CYAN}Tip:{RESET} {WHITE}{tip[:51]}{RESET}"
    row_tip = f"{BRIGHT_CYAN}│{RESET}" + pad_ansi(tip_line, 58) + f"{BRIGHT_CYAN}│{RESET}"

    if is_once:
        dots = f"{BRIGHT_GREEN}●{RESET} Ready"
        footer_right = f"{GRAY}--once snapshot{RESET} "
    else:
        dots = "".join(
            f"{BRIGHT_CYAN}●{RESET}" if i == profile_index else f"{GRAY}○{RESET}"
            for i in range(profile_total)
        )
        dots = f"[{dots}] GPU {profile_index + 1}/{profile_total}"
        footer_right = f"{GRAY}Ctrl+C to exit{RESET} "

    footer_left = f" {dots}"
    footer_gap = 58 - visible_len(footer_left) - visible_len(footer_right)
    row_footer = (
        f"{BRIGHT_CYAN}│{RESET}"
        + pad_ansi(footer_left + " " * max(1, footer_gap) + footer_right, 58)
        + f"{BRIGHT_CYAN}│{RESET}"
    )

    bottom = f"{BRIGHT_CYAN}└{'─' * 58}┘{RESET}"

    frame = [
        top,
        row_title,
        sep_top,
        row_spec,
        tbl_top,
        tbl_hdr,
        tbl_sep,
        *rows,
        tbl_bot,
        row_score,
        row_tip,
        row_footer,
        bottom,
    ]
    return frame


def run_once(profile_index: int = 0) -> None:
    """Print one finished 60x18 colored capability picture and exit."""
    profiles = load_profiles()
    idx = profile_index % len(profiles)
    profile = profiles[idx]
    results = evaluate_profile(profile)
    frame = render_frame(
        profile,
        results,
        revealed_count=len(results),
        profile_index=idx,
        profile_total=len(profiles),
        is_once=True,
    )
    sys.stdout.write("\n".join(frame) + "\n")
    sys.stdout.flush()


def run_animation() -> None:
    """Run the continuous 60x18 terminal animation until Ctrl+C."""
    profiles = load_profiles()
    sys.stdout.write(HIDE_CURSOR + HOME_CLEAR)
    sys.stdout.flush()
    try:
        profile_idx = 0
        spinner_idx = 0
        while True:
            profile = profiles[profile_idx % len(profiles)]
            results = evaluate_profile(profile)
            # Phase 1: sweep/probe each format row
            for revealed in range(len(results) + 1):
                for _ in range(3):
                    frame = render_frame(
                        profile,
                        results,
                        revealed_count=revealed,
                        profile_index=profile_idx % len(profiles),
                        profile_total=len(profiles),
                        spinner_idx=spinner_idx,
                        is_once=False,
                    )
                    sys.stdout.write(HOME + "\n".join(frame))
                    sys.stdout.flush()
                    spinner_idx += 1
                    time.sleep(0.12)
            # Phase 2: hold finished view briefly before next GPU
            for _ in range(18):
                frame = render_frame(
                    profile,
                    results,
                    revealed_count=len(results),
                    profile_index=profile_idx % len(profiles),
                    profile_total=len(profiles),
                    spinner_idx=spinner_idx,
                    is_once=False,
                )
                sys.stdout.write(HOME + "\n".join(frame))
                sys.stdout.flush()
                spinner_idx += 1
                time.sleep(0.15)
            profile_idx += 1
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(RESET + SHOW_CURSOR + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """Entry point for the GPU capability checker CLI."""
    parser = argparse.ArgumentParser(
        description="Check GPU video decode/encode capabilities for the AI Video Lab."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished 60x18 picture in color and exit.",
    )
    parser.add_argument(
        "--profile",
        type=int,
        default=0,
        help="Profile index to show in --once mode (default: 0).",
    )
    args = parser.parse_args(argv)
    if args.once:
        run_once(profile_index=args.profile)
    else:
        run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
