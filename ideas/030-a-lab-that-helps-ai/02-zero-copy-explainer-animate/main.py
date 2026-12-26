"""Zero-copy explainer: GPU-resident video frames vs main-memory roundtrips."""

from __future__ import annotations

import argparse
import re
import signal
import sys
import time
from dataclasses import dataclass

FRAME_BYTES = 1920 * 1080 * 4  # 8,294,400 B (1080p RGBA frame)
WIDTH = 60
HEIGHT = 18
PANEL_WIDTH = 30
INNER_WIDTH = 28
BOX_INNER_WIDTH = 24

ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"
CYAN = "\x1b[36m"
BRIGHT_GREEN = "\x1b[92m"
YELLOW = "\x1b[33m"
BRIGHT_RED = "\x1b[91m"
BLUE = "\x1b[34m"
MAGENTA = "\x1b[35m"
WHITE = "\x1b[97m"


@dataclass
class SimState:
    """Simulation state for both zero-copy and copy-roundtrip pipelines."""

    tick: int = 0
    zc_decoded: int = 1
    zc_analyzed: int = 0
    copy_decoded: int = 1
    copy_to_ram: int | None = None
    copy_in_ram: int | None = None
    copy_to_gpu: int | None = None
    copy_analyzed: int = 0
    bytes_moved_zc: int = 0
    bytes_moved_copy: int = 0


def visible_len(text: str) -> int:
    """Return display length of a string excluding ANSI escape sequences."""
    return len(ANSI_RE.sub("", text))


def pad_ansi(text: str, width: int) -> str:
    """Pad a string containing ANSI codes with spaces to exact visible width."""
    vis = visible_len(text)
    if vis >= width:
        return text
    return text + " " * (width - vis)


def step_simulation(state: SimState) -> SimState:
    """Advance the zero-copy and copy-roundtrip pipelines by one tick."""
    t = state.tick + 1

    # Zero-copy pipeline: decodes and analyzes a frame every 2 ticks, 0 B PCIe.
    zc_decoded = state.zc_decoded
    zc_analyzed = state.zc_analyzed
    if t % 2 == 0:
        zc_analyzed = zc_decoded
        zc_decoded += 1

    # Copy-roundtrip pipeline: each frame travels GPU -> RAM -> GPU (2 x 8.3 MB).
    copy_decoded = state.copy_decoded
    copy_to_ram = state.copy_to_ram
    copy_in_ram = state.copy_in_ram
    copy_to_gpu = state.copy_to_gpu
    copy_analyzed = state.copy_analyzed
    bytes_moved_copy = state.bytes_moved_copy

    phase = t % 4
    if phase == 1:
        if copy_to_gpu is not None:
            copy_analyzed = copy_to_gpu
            copy_to_gpu = None
        copy_to_ram = copy_decoded
        copy_decoded += 1
        bytes_moved_copy += FRAME_BYTES
    elif phase == 2:
        if copy_to_ram is not None:
            copy_in_ram = copy_to_ram
            copy_to_ram = None
    elif phase == 3:
        if copy_in_ram is not None:
            copy_to_gpu = copy_in_ram
            copy_in_ram = None
            bytes_moved_copy += FRAME_BYTES

    return SimState(
        tick=t,
        zc_decoded=zc_decoded,
        zc_analyzed=zc_analyzed,
        copy_decoded=copy_decoded,
        copy_to_ram=copy_to_ram,
        copy_in_ram=copy_in_ram,
        copy_to_gpu=copy_to_gpu,
        copy_analyzed=copy_analyzed,
        bytes_moved_zc=0,
        bytes_moved_copy=bytes_moved_copy,
    )


def format_bytes_short(num_bytes: int) -> str:
    """Format byte count with thousands separators."""
    return f"{num_bytes:,} B"


def render_frame(state: SimState, use_color: bool = True) -> str:
    """Render one 60x18 frame comparing zero-copy and copy-roundtrip pipelines."""
    g = BRIGHT_GREEN if use_color else ""
    r = BRIGHT_RED if use_color else ""
    y = YELLOW if use_color else ""
    c = CYAN if use_color else ""
    b = BLUE if use_color else ""
    m = MAGENTA if use_color else ""
    w = WHITE if use_color else ""
    dim = DIM if use_color else ""
    bold = BOLD if use_color else ""
    rst = RESET if use_color else ""

    def tag(num: int | None, col: str) -> str:
        if num is None or num <= 0:
            return f"{dim}[   ]{rst}"
        return f"{bold}{col}[F{num % 100:02d}]{rst}"

    def panel(inner: str, bcol: str) -> str:
        return f"{bcol}│{rst}{pad_ansi(inner, INNER_WIDTH)}{bcol}│{rst}"

    def inner_box(content: str, outer_col: str, box_col: str) -> str:
        body = f" {box_col}│{rst}{pad_ansi(content, BOX_INNER_WIDTH)}{box_col}│{rst} "
        return panel(body, outer_col)

    mb = FRAME_BYTES / 1_000_000
    header = (
        f"{bold}{w}VIDEO AI LAB{rst} {dim}│{rst} "
        f"{c}Zero-Copy vs Copy{rst} {dim}({mb:.1f} MB/frame){rst}"
    )
    rows: list[str] = [pad_ansi(header, WIDTH)]

    # Row 2: Top panel borders
    rows.append(
        f"{g}┌─ ZERO-COPY (GPU ONLY) ─────┐{rst}"
        f"{r}┌─ COPY (GPU <-> RAM) ───────┐{rst}"
    )

    # Rows 3-6: GPU VRAM Decode boxes
    rows.append(
        panel(f" {g}┌────────────────────────┐{rst} ", g)
        + panel(f" {c}┌────────────────────────┐{rst} ", r)
    )
    rows.append(
        inner_box(f" {bold}GPU VRAM:{rst} Decode", g, g)
        + inner_box(f" {bold}GPU VRAM:{rst} Decode", r, c)
    )

    zc_dec = tag(state.zc_decoded, g)
    cp_dec = tag(state.copy_decoded, c)
    zc_pulse = f"{g}in-place!{rst}" if state.tick % 2 == 0 else f"{dim}ready...{rst}"
    cp_out = f"{y}──▶ RAM{rst}" if state.copy_to_ram else f"{dim}queued{rst}"
    rows.append(
        inner_box(f"  {zc_dec}  {zc_pulse}", g, g)
        + inner_box(f"  {cp_dec}  {cp_out}", r, c)
    )
    rows.append(
        panel(f" {g}└───────────┬────────────┘{rst} ", g)
        + panel(f" {c}└───────────┼────────────┘{rst} ", r)
    )

    # Row 7: Bus hop 1 (GPU -> RAM)
    zc_ptr = f"{g}ptr──▶{rst}" if state.tick % 2 == 1 else f"{dim}  │   {rst}"
    cp_hop1 = (
        f"{y}PCIe ▼{rst} {tag(state.copy_to_ram, y)} {r}{mb:.1f} MB{rst}"
        if state.copy_to_ram
        else f"{dim}PCIe │       {mb:.1f} MB{rst}"
    )
    rows.append(
        panel(f"           {zc_ptr} {g}0 B PCIe{rst}", g)
        + panel(f"   {cp_hop1}", r)
    )

    # Rows 8-11: Middle section (No copy vs Main Memory)
    rows.append(
        panel(f"             {g}│{rst}", g)
        + panel(f" {m}┌───────────▼────────────┐{rst} ", r)
    )
    rows.append(
        panel(f"      {g}(Stays in VRAM!){rst}", g)
        + inner_box(f" {bold}MAIN MEMORY (RAM){rst}", r, m)
    )

    cp_ram_tag = tag(state.copy_in_ram, m)
    cp_ram_note = f"{m}CPU copy buf{rst}" if state.copy_in_ram else f"{dim}idle buffer{rst}"
    rows.append(
        panel(f"      {dim}No CPU roundtrip{rst}", g)
        + inner_box(f"  {cp_ram_tag}  {cp_ram_note}", r, m)
    )
    rows.append(
        panel(f"             {g}│{rst}", g)
        + panel(f" {m}└───────────┬────────────┘{rst} ", r)
    )

    # Row 12: Bus hop 2 (RAM -> GPU)
    cp_hop2 = (
        f"{y}PCIe ▼{rst} {tag(state.copy_to_gpu, y)} {r}{mb:.1f} MB{rst}"
        if state.copy_to_gpu
        else f"{dim}PCIe │       {mb:.1f} MB{rst}"
    )
    rows.append(
        panel(f"             {g}▼{rst}", g)
        + panel(f"   {cp_hop2}", r)
    )

    # Rows 13-16: GPU VRAM AI Vision boxes
    rows.append(
        panel(f" {g}┌───────────┴────────────┐{rst} ", g)
        + panel(f" {b}┌───────────▼────────────┐{rst} ", r)
    )
    rows.append(
        inner_box(f" {bold}GPU VRAM:{rst} AI Vision", g, g)
        + inner_box(f" {bold}GPU VRAM:{rst} AI Vision", r, b)
    )

    zc_vis = tag(state.zc_analyzed, g)
    cp_vis = tag(state.copy_analyzed, b)
    rows.append(
        inner_box(f"  {zc_vis}  {g}done:{rst} {state.zc_analyzed}", g, g)
        + inner_box(f"  {cp_vis}  {b}done:{rst} {state.copy_analyzed}", r, b)
    )
    rows.append(
        panel(f" {g}└────────────────────────┘{rst} ", g)
        + panel(f" {b}└────────────────────────┘{rst} ", r)
    )

    # Row 17: Bytes moved counter
    zc_bytes_str = f" {bold}{g}Moved:{rst} {g}{format_bytes_short(state.bytes_moved_zc)}{rst}"
    cp_bytes_str = f" {bold}{r}Moved:{rst} {r}{format_bytes_short(state.bytes_moved_copy)}{rst}"
    rows.append(panel(zc_bytes_str, g) + panel(cp_bytes_str, r))

    # Row 18: Bottom panel borders
    rows.append(
        f"{g}└────────────────────────────┘{rst}"
        f"{r}└────────────────────────────┘{rst}"
    )

    return "\n".join(rows)


def run_once() -> None:
    """Advance simulation to a representative finished snapshot and print it."""
    state = SimState()
    for _ in range(15):
        state = step_simulation(state)
    print(render_frame(state, use_color=True))


def run_animation(interval: float = 0.25) -> int:
    """Run the live terminal animation until Ctrl+C or SIGTERM."""
    running = True

    def handle_sigterm(_signum: int, _frame: object) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, handle_sigterm)
    state = SimState()

    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    try:
        while running:
            sys.stdout.write("\x1b[H")
            sys.stdout.write(render_frame(state, use_color=True))
            sys.stdout.write("\n")
            sys.stdout.flush()
            time.sleep(interval)
            state = step_simulation(state)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write(f"{RESET}\x1b[?25h\n")
        sys.stdout.flush()
    return 0


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Zero-copy vs copy-roundtrip video frame explainer."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished picture in colour and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        run_once()
        return 0
    return run_animation()


if __name__ == "__main__":
    raise SystemExit(main())
