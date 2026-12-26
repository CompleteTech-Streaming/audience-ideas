# Fair Race — AI Video Lab

Compares two video-understanding methods (**FlowScan** vs **ClipGrid**) in alternating execution order (`A->B`, then `B->A`) over 6 repeated rounds with simulated timings.

When the paired timing difference falls within the noise margin (`|mean diff| <= 2 * SE`), the race refuses to declare a winner.

## Run

```bash
# Live 60x18 animation (Ctrl+C to quit)
../py ideas/030-a-lab-that-helps-ai/13-fair-race-compare-two/main.py

# Single 60x18 finished picture
../py ideas/030-a-lab-that-helps-ai/13-fair-race-compare-two/main.py --once

# Tests
../py -m pytest ideas/030-a-lab-that-helps-ai/13-fair-race-compare-two -q
```
