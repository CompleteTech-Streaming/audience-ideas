# Speculative Decoding Race

A 60x18 terminal visualizer for the AI video understanding lab.

A small **draft** helper quickly guesses the next 4 caption tokens for a video clip, and the **big** verifier model checks all of them in a single pass—accepting matching tokens (`✓`) or stopping at the first mismatch (`✗`) to supply the right word. The race bars and sparkline track the live speedup over standard 1-token-per-step decoding.

## Run

```bash
../py ideas/030-a-lab-that-helps-ai/15-speculative-decoding-race-a/main.py
```

Press `Ctrl+C` to exit cleanly.

## Single Frame

```bash
../py ideas/030-a-lab-that-helps-ai/15-speculative-decoding-race-a/main.py --once
```

## Test

```bash
../py -m pytest ideas/030-a-lab-that-helps-ai/15-speculative-decoding-race-a -q
```
