"""Tests for the Video AI Lab stream scheduler."""

from __future__ import annotations

from pathlib import Path
import subprocess
import sys

import pytest

import main as sched_mod


def test_limit_per_gpu_never_exceeded() -> None:
    sched = sched_mod.StreamScheduler(num_gpus=3, limit_per_gpu=2, seed=7)
    for _ in range(25):
        sched.enqueue()
    for _ in range(20):
        sched.step(spawn_jobs=False)
        for gpu in sched.gpus:
            assert len(gpu) <= 2


def test_higher_limit_increases_throughput_and_reduces_wait() -> None:
    results: dict[int, tuple[float, float]] = {}
    for lim in (1, 3):
        sched = sched_mod.StreamScheduler(num_gpus=3, limit_per_gpu=lim, seed=99)
        for _ in range(30):
            sched.enqueue(work_total=3.0)
        for _ in range(40):
            sched.step(spawn_jobs=False)
        st = sched.stats_by_limit[lim]
        results[lim] = (st.throughput, st.avg_wait)

    tput_1, wait_1 = results[1]
    tput_3, wait_3 = results[3]
    assert tput_3 > tput_1
    assert wait_3 < wait_1


def test_invalid_limits_and_gpu_count_raise() -> None:
    with pytest.raises(ValueError):
        sched_mod.StreamScheduler(num_gpus=0, limit_per_gpu=1)
    with pytest.raises(ValueError):
        sched_mod.StreamScheduler(num_gpus=2, limit_per_gpu=0)

    sched = sched_mod.StreamScheduler(num_gpus=2, limit_per_gpu=1)
    with pytest.raises(ValueError):
        sched.set_limit(0)


def test_queue_full_drops_and_empty_wait_is_zero() -> None:
    sched = sched_mod.StreamScheduler(num_gpus=1, limit_per_gpu=1, max_queue=3)
    assert sched.current_wait_avg() == 0.0
    assert sched.current_wait_max() == 0.0
    for _ in range(5):
        sched.enqueue(work_total=2.0)
    assert len(sched.queue) == 3
    assert sched.dropped_count == 2


def test_render_frame_fits_60x18_with_ansi() -> None:
    sched = sched_mod.build_once_scheduler()
    frame = sched_mod.render_frame(sched)
    lines = frame.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert sched_mod.visible_len(line) <= 60
    assert "\x1b[" in frame


def test_cli_once_flag() -> None:
    script = Path(__file__).with_name("main.py")
    proc = subprocess.run(
        [sys.executable, str(script), "--once"],
        capture_output=True,
        text=True,
        timeout=2,
        check=True,
    )
    lines = proc.stdout.splitlines()
    assert 1 <= len(lines) <= 18
    for line in lines:
        assert sched_mod.visible_len(line) <= 60
    assert "\x1b[" in proc.stdout
