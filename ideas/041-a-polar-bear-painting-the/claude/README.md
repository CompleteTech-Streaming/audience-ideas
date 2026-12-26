# A Polar Bear Painting the Northern Lights

A polar bear stands on the ice under a starry sky and sweeps a big brush across the night, painting the northern lights one stroke at a time. When the sky is finished, it shimmers for a few seconds and the painting starts again.

## Run

```bash
../py ideas/041-a-polar-bear-painting-the/claude/main.py
```

Press `Ctrl+C` to exit cleanly.

Print one finished picture:

```bash
../py ideas/041-a-polar-bear-painting-the/claude/main.py --once
```

## Test

```bash
../py -m pytest ideas/041-a-polar-bear-painting-the/claude -q
```

The tests never run the endless animation. Standard library only.
