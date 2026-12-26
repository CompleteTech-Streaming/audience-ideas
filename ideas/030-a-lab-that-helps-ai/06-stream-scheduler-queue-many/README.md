# Stream Scheduler (Video AI Lab)

A 60x18 terminal simulation of a video-understanding AI cluster that queues incoming video jobs (`clip`, `pose`, `track`, `scene`, `audio`, `label`) across GPUs with a configurable per-GPU concurrency limit.

## Features

- Enforces a per-GPU active job limit (`1` to `4` jobs/GPU) across 3 GPUs.
- Shows live queue depth, active GPU worker slots, and queue wait times.
- Compares total throughput (`jobs/s` and `fps`) and average wait time across GPU limits, plus a live throughput sparkline.

## Run

```bash
../py ideas/030-a-lab-that-helps-ai/06-stream-scheduler-queue-many/main.py
../py ideas/030-a-lab-that-helps-ai/06-stream-scheduler-queue-many/main.py --once
../py -m pytest ideas/030-a-lab-that-helps-ai/06-stream-scheduler-queue-many -q
```
