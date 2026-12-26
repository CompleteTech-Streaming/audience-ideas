# Prompt Cache Simulator

Part of **A lab that helps AI understand video**.

Shows how much of a prompt is reused from the KV cache when its beginning stays the same (`Run A`), and how changing one early word invalidates every token after it (`Run B`).

## Run

```bash
# Live 60x18 terminal animation (Ctrl+C to quit)
../py ideas/030-a-lab-that-helps-ai/14-prompt-cache-simulator-show/main.py

# Single finished frame
../py ideas/030-a-lab-that-helps-ai/14-prompt-cache-simulator-show/main.py --once
```

## Test

```bash
../py -m pytest ideas/030-a-lab-that-helps-ai/14-prompt-cache-simulator-show -q
```
