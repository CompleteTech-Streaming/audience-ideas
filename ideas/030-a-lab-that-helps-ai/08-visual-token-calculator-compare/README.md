# Visual Token Calculator

A terminal scene for **A lab that helps AI understand video** (`030-a-lab-that-helps-ai`).

It compares the estimated token count for a page represented as **text** versus as an **image** (patch grid), clearly labelled as an estimate, with `patch_size` and `image_size` as inputs.

## Usage

Run the animated 60×18 terminal view (press `Ctrl+C` to exit cleanly):

```bash
../py ideas/030-a-lab-that-helps-ai/08-visual-token-calculator-compare/main.py
```

Print a single 60×18 snapshot and exit:

```bash
../py ideas/030-a-lab-that-helps-ai/08-visual-token-calculator-compare/main.py --once
```

Pass custom inputs:

```bash
../py ideas/030-a-lab-that-helps-ai/08-visual-token-calculator-compare/main.py --once --patch-size 14 --image-size 1024x1280 --words 450
```

## Tests

```bash
../py -m pytest ideas/030-a-lab-that-helps-ai/08-visual-token-calculator-compare -q
```
