"""Stream scheduler: queue video AI jobs with a per-GPU concurrency limit."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import random
import re
import sys
import time

WIDTH = 60
HEIGHT = 18
INNER_WIDTH = WIDTH - 4  # "│ " + content + " │"
LIMITS = (1, 2, 3, 4)
JOB_KINDS = ("clip", "pose", "track", "scene", "audio", "label")
SPARK_CHARS = "▁▂▃▄▅▆▇█"

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

# ANSI colour codes
RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"
CYAN = "\x1b[36m"
BRIGHT_CYAN = "\x1b[96m"
GREEN = "\x1b[32m"
BRIGHT_GREEN = "\x1b[92m"
YELLOW = "\x1b[33m"
BRIGHT_YELLOW = "\x1b[93m"
RED = "\x1b[31m"
BRIGHT_RED = "\x1b[91m"
MAGENTA = "\x1b[35m"
WHITE = "\x1b[97m"


def visible_len(text: str) -> int:
    """Return display width of text after stripping ANSI SGR sequences."""
    return len(ANSI_RE.sub("", text))


def pad_ansi(text: str, width: int) -> str:
    """Pad or trim text to exact visible width, preserving ANSI codes."""
    vis = visible_len(text)
    if vis < width:
        return text + " " * (width - vis)
    if vis == width:
        return text
    # Trim visible characters while keeping ANSI codes intact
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


def bar(ratio: float, width: int, fill_col: str = BRIGHT_GREEN) -> str:
    """Render a fixed-width progress bar with ANSI colour."""
    clamped = max(0.0, min(1.0, ratio))
    filled = int(round(clamped * width))
    empty = width - filled
    return f"{fill_col}{'█' * filled}{DIM}{'░' * empty}{RESET}"


@dataclass
class VideoJob:
    """A single video understanding job in the scheduler."""

    job_id: int
    kind: str
    work_total: float
    work_done: float = 0.0
    enqueued_tick: int = 0
    started_tick: int | None = None

    @property
    def progress(self) -> float:
        if self.work_total <= 0:
            return 1.0
        return min(1.0, self.work_done / self.work_total)

    @property
    def is_done(self) -> bool:
        return self.work_done >= self.work_total


@dataclass
class LimitStats:
    """Aggregated throughput and wait metrics for one per-GPU limit."""

    ticks: int = 0
    completed: int = 0
    wait_sum: float = 0.0
    started_count: int = 0
    max_wait: float = 0.0

    @property
    def throughput(self) -> float:
        """Completed jobs per second (10 ticks = 1 simulated second)."""
        if self.ticks <= 0:
            return 0.0
        return self.completed / (self.ticks / 10.0)

    @property
    def avg_wait(self) -> float:
        """Average queue wait in simulated seconds."""
        if self.started_count <= 0:
            return 0.0
        return (self.wait_sum / self.started_count) / 10.0


@dataclass
class StreamScheduler:
    """Queues video jobs across GPUs with a configurable per-GPU limit."""

    num_gpus: int = 3
    limit_per_gpu: int = 2
    seed: int = 42
    tick: int = 0
    next_job_id: int = 1
    queue: list[VideoJob] = field(default_factory=list)
    gpus: list[list[VideoJob]] = field(init=False)
    done_count: int = 0
    dropped_count: int = 0
    max_queue: int = 40
    stats_by_limit: dict[int, LimitStats] = field(init=False)
    recent_done: list[int] = field(default_factory=list)
    tput_history: list[float] = field(default_factory=list)
    _rng: random.Random = field(init=False, repr=False)

    def __post_init__(self) -> None:
        if self.num_gpus < 1:
            raise ValueError("num_gpus must be >= 1")
        if self.limit_per_gpu < 1:
            raise ValueError("limit_per_gpu must be >= 1")
        self._rng = random.Random(self.seed)
        self.gpus = [[] for _ in range(self.num_gpus)]
        self.stats_by_limit = {lim: LimitStats() for lim in LIMITS}

    def set_limit(self, limit: int) -> None:
        """Change the per-GPU concurrency limit."""
        if limit < 1:
            raise ValueError("limit_per_gpu must be >= 1")
        self.limit_per_gpu = limit
        if limit not in self.stats_by_limit:
            self.stats_by_limit[limit] = LimitStats()

    def enqueue(self, kind: str | None = None, work_total: float | None = None) -> VideoJob | None:
        """Add a video job to the waiting queue, returning None if queue is full."""
        if len(self.queue) >= self.max_queue:
            self.dropped_count += 1
            return None
        chosen_kind = kind or self._rng.choice(JOB_KINDS)
        work = work_total if work_total is not None else self._rng.uniform(2.2, 4.2)
        job = VideoJob(
            job_id=self.next_job_id,
            kind=chosen_kind,
            work_total=work,
            enqueued_tick=self.tick,
        )
        self.next_job_id += 1
        self.queue.append(job)
        return job

    def _per_job_rate(self, active_on_gpu: int) -> float:
        """Compute per-job progress per tick under GPU sharing contention."""
        if active_on_gpu <= 0:
            return 0.0
        # Slight contention penalty as more jobs share one GPU's memory/SMs.
        return 0.42 / (1.0 + 0.18 * (active_on_gpu - 1))

    def _dispatch(self, stats: LimitStats) -> None:
        """Move queued jobs onto GPUs with available slots under limit_per_gpu."""
        for gpu in self.gpus:
            while len(gpu) < self.limit_per_gpu and self.queue:
                job = self.queue.pop(0)
                job.started_tick = self.tick
                wait_ticks = self.tick - job.enqueued_tick
                stats.wait_sum += wait_ticks
                stats.started_count += 1
                stats.max_wait = max(stats.max_wait, wait_ticks / 10.0)
                gpu.append(job)

    def step(self, spawn_jobs: bool = True) -> int:
        """Advance simulation by 1 tick; return number of jobs completed this tick."""
        self.tick += 1
        stats = self.stats_by_limit.setdefault(self.limit_per_gpu, LimitStats())
        stats.ticks += 1

        if spawn_jobs:
            # Steady stream (~0.82 jobs/tick) with occasional bursts.
            arrivals = 1 if self._rng.random() < 0.68 else 0
            if self._rng.random() < 0.14:
                arrivals += 1
            for _ in range(arrivals):
                self.enqueue()

        # Dispatch queued jobs onto GPUs with free slots under limit_per_gpu.
        self._dispatch(stats)

        # Advance active jobs on each GPU.
        completed_now = 0
        for idx, gpu in enumerate(self.gpus):
            rate = self._per_job_rate(len(gpu))
            remaining: list[VideoJob] = []
            for job in gpu:
                job.work_done += rate
                if job.is_done:
                    self.done_count += 1
                    stats.completed += 1
                    completed_now += 1
                else:
                    remaining.append(job)
            self.gpus[idx] = remaining

        # Immediately backfill any newly freed GPU slots from the queue.
        self._dispatch(stats)

        self.recent_done.append(completed_now)
        if len(self.recent_done) > 10:
            self.recent_done.pop(0)
        window_secs = max(0.1, len(self.recent_done) / 10.0)
        self.tput_history.append(sum(self.recent_done) / window_secs)
        if len(self.tput_history) > 36:
            self.tput_history.pop(0)
        return completed_now

    def current_wait_avg(self) -> float:
        """Current average age (in seconds) of jobs sitting in the queue."""
        if not self.queue:
            return 0.0
        total_ticks = sum(self.tick - job.enqueued_tick for job in self.queue)
        return (total_ticks / len(self.queue)) / 10.0

    def current_wait_max(self) -> float:
        """Maximum age (in seconds) of jobs sitting in the queue."""
        if not self.queue:
            return 0.0
        return max(self.tick - job.enqueued_tick for job in self.queue) / 10.0


def _frame_line(content: str) -> str:
    """Wrap content in side box borders padded to WIDTH."""
    return f"{CYAN}│{RESET} {pad_ansi(content, INNER_WIDTH)} {CYAN}│{RESET}"


def _section_line(title: str) -> str:
    """Render a labelled horizontal divider of exact WIDTH."""
    prefix = f"├─ {title} "
    dashes = "─" * max(0, WIDTH - len(prefix) - 1)
    return f"{CYAN}{prefix}{dashes}┤{RESET}"


def _gpu_row(idx: int, jobs: list[VideoJob], limit: int) -> str:
    """Format one GPU worker line showing up to 2 job slots and utilisation."""
    slot_texts: list[str] = []
    for slot_i in range(min(2, limit)):
        if slot_i < len(jobs):
            job = jobs[slot_i]
            pbar = bar(job.progress, 5, BRIGHT_GREEN if slot_i == 0 else BRIGHT_YELLOW)
            label = f"{job.kind[:5]:<5}"
            slot_texts.append(f"[{pbar}]{WHITE}{label}#{job.job_id:<2}{RESET}")
        else:
            slot_texts.append(f"[{DIM}░░░░░{RESET}]{DIM}idle    {RESET}")

    slots_joined = " ".join(slot_texts)
    if limit > 2:
        extra = max(0, len(jobs) - 2)
        slots_joined = f"{slots_joined} {MAGENTA}+{extra}{RESET}"

    util = int(min(100, round((len(jobs) / max(1, limit)) * 96)))
    util_col = BRIGHT_GREEN if util >= 75 else (BRIGHT_YELLOW if util >= 40 else DIM)
    right = f"{len(jobs)}/{limit} {util_col}{util:>3}%{RESET}"
    left_width = INNER_WIDTH - visible_len(right) - 1
    left = pad_ansi(f"{BRIGHT_CYAN}G{idx}{RESET} {slots_joined}", left_width)
    return _frame_line(f"{left} {right}")


def render_frame(sched: StreamScheduler) -> str:
    """Render the complete 60x18 scheduler dashboard as an ANSI string."""
    lines: list[str] = []

    # Row 1: Top border with title and active limit badge
    badge = f"[GPU LIM: {sched.limit_per_gpu}]"
    title_left = "┌─ VIDEO AI LAB · STREAM SCHEDULER "
    fill = "─" * max(1, WIDTH - len(title_left) - len(badge) - 2)
    lines.append(
        f"{CYAN}{title_left}{fill}{RESET}{BOLD}{BRIGHT_YELLOW}{badge}{RESET}{CYAN}─┐{RESET}"
    )

    # Row 2: Summary counters
    active_jobs = sum(len(g) for g in sched.gpus)
    cap = sched.num_gpus * sched.limit_per_gpu
    summary = (
        f"{WHITE}Queue:{RESET} {BRIGHT_YELLOW}{len(sched.queue):>2}{RESET}  "
        f"{WHITE}Active:{RESET} {BRIGHT_GREEN}{active_jobs:>2}/{cap:<2}{RESET}  "
        f"{WHITE}Done:{RESET} {BRIGHT_CYAN}{sched.done_count:>3}{RESET}  "
        f"{DIM}Tick: {sched.tick:04d}{RESET}"
    )
    lines.append(_frame_line(summary))

    # Rows 3-6: GPU workers
    lines.append(_section_line(f"GPU WORKERS (limit {sched.limit_per_gpu}/GPU)"))
    for idx in range(sched.num_gpus):
        lines.append(_gpu_row(idx, sched.gpus[idx], sched.limit_per_gpu))

    # Rows 7-9: Incoming queue & live wait bar
    lines.append(_section_line("INCOMING QUEUE (next up)"))
    if sched.queue:
        preview = " ".join(
            f"{BRIGHT_CYAN}#{j.job_id}{RESET} {WHITE}{j.kind[:4]}{RESET}"
            for j in sched.queue[:4]
        )
        rest = len(sched.queue) - 4
        if rest > 0:
            preview += f" {DIM}(+{rest} more){RESET}"
        queue_line = f"{BRIGHT_YELLOW}>{RESET} {preview}"
    else:
        queue_line = f"{DIM}> queue empty — GPUs keeping up with stream{RESET}"
    lines.append(_frame_line(queue_line))

    cur_wait = sched.current_wait_avg()
    max_wait = sched.current_wait_max()
    wait_col = BRIGHT_RED if cur_wait > 2.5 else (BRIGHT_YELLOW if cur_wait > 1.0 else BRIGHT_GREEN)
    wait_bar = bar(cur_wait / 4.0, 16, wait_col)
    lines.append(
        _frame_line(
            f"{WHITE}Wait:{RESET} [{wait_bar}] {wait_col}avg {cur_wait:.1f}s{RESET} {DIM}(max {max_wait:.1f}s){RESET}"
        )
    )

    # Rows 10-14: Throughput & wait comparison across limits 1..4
    lines.append(_section_line("THROUGHPUT & WAIT BY GPU LIMIT"))
    max_tput = max([s.throughput for s in sched.stats_by_limit.values()] + [3.5])
    max_wt = max([s.avg_wait for s in sched.stats_by_limit.values()] + [2.5])
    for lim in LIMITS:
        st = sched.stats_by_limit[lim]
        is_cur = lim == sched.limit_per_gpu
        marker = f"{BOLD}{BRIGHT_YELLOW}*{RESET}" if is_cur else " "
        tag = f"{BOLD}{WHITE}L={lim}{RESET}" if is_cur else f"{DIM}L={lim}{RESET}"
        tp = st.throughput
        wt = st.avg_wait
        tp_bar = bar(tp / max_tput, 11, BRIGHT_GREEN if tp >= 6.0 else BRIGHT_CYAN)
        wt_col = BRIGHT_RED if wt > 2.0 else (BRIGHT_YELLOW if wt > 1.0 else BRIGHT_GREEN)
        wt_bar = bar(wt / max_wt, 10, wt_col)
        row = f"{marker}{tag} Tput {tp_bar} {tp:4.1f}/s │ Wait {wt_bar} {wt:4.1f}s"
        lines.append(_frame_line(row))

    # Rows 15-17: Live throughput & sparkline
    lines.append(_section_line("LIVE STREAM METRICS"))
    cur_st = sched.stats_by_limit[sched.limit_per_gpu]
    cur_tput = cur_st.throughput
    fps = int(round(cur_tput * 60))
    lines.append(
        _frame_line(
            f"{WHITE}Total Tput:{RESET} {BRIGHT_GREEN}{cur_tput:4.1f} jobs/s{RESET} "
            f"{DIM}({fps:>3} fps){RESET}   {WHITE}Dropped:{RESET} {sched.dropped_count}"
        )
    )

    hist = sched.tput_history[-36:]
    peak = max(hist + [1.0])
    spark = "".join(
        SPARK_CHARS[min(len(SPARK_CHARS) - 1, int((v / peak) * (len(SPARK_CHARS) - 1)))]
        for v in hist
    )
    lines.append(_frame_line(f"{WHITE}Tput Trend:{RESET} {BRIGHT_CYAN}{spark}{RESET}"))

    # Row 18: Bottom border
    footer_right = " Ctrl+C quit ─┘"
    lines.append(f"{CYAN}└{'─' * (WIDTH - len(footer_right) - 1)}{footer_right}{RESET}")

    return "\n".join(lines[:HEIGHT])


def build_once_scheduler() -> StreamScheduler:
    """Run a deterministic warmup across limits 1..4 and return a snapshot at limit 2."""
    sched = StreamScheduler(num_gpus=3, limit_per_gpu=4, seed=2026)
    for _ in range(4):
        sched.enqueue()
    for lim, ticks in ((4, 35), (3, 35), (1, 40), (2, 30)):
        sched.set_limit(lim)
        for _ in range(ticks):
            sched.step(spawn_jobs=True)
    return sched


def run_animation() -> None:
    """Run the live 60x18 terminal animation until Ctrl+C."""
    sched = StreamScheduler(num_gpus=3, limit_per_gpu=1, seed=2026)
    limit_idx = 0
    ticks_in_phase = 0
    phase_length = 40

    sys.stdout.write("\x1b[?25l\x1b[2J")
    sys.stdout.flush()
    try:
        while True:
            sched.step(spawn_jobs=True)
            ticks_in_phase += 1
            if ticks_in_phase >= phase_length:
                ticks_in_phase = 0
                limit_idx = (limit_idx + 1) % len(LIMITS)
                sched.set_limit(LIMITS[limit_idx])

            frame = render_frame(sched)
            sys.stdout.write("\x1b[H" + frame + "\n")
            sys.stdout.flush()
            time.sleep(0.09)
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[?25h" + RESET + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for the stream scheduler."""
    parser = argparse.ArgumentParser(
        description="Video AI Lab stream scheduler (60x18 terminal scene)."
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Print one finished coloured frame (<=60x18) and exit.",
    )
    args = parser.parse_args(argv)

    if args.once:
        sched = build_once_scheduler()
        print(render_frame(sched) + RESET)
        return 0

    run_animation()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
