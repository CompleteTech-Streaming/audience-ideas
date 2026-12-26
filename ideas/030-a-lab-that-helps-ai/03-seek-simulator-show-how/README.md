# Seek Simulator

A 60x18 terminal scene showing how many frames a video decoder must read to reach one target frame when keyframes (I-frames) appear every **1, 4, 30, or 250 frames**.

## Run

```bash
# Animated terminal simulation (Ctrl+C to quit cleanly)
../py ideas/030-a-lab-that-helps-ai/03-seek-simulator-show-how/main.py

# Single finished frame in colour
../py ideas/030-a-lab-that-helps-ai/03-seek-simulator-show-how/main.py --once
```

## Test

```bash
../py -m pytest ideas/030-a-lab-that-helps-ai/03-seek-simulator-show-how -q
```
