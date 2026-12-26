# Page Packer

Packs plain text into four tidy pages on a single 1920x1080 video frame (2x2 quadrants: `TL`, `TR`, `BL`, `BR`) and locates the page, quadrant, and pixel coordinates holding a given word.

## Run

```bash
python3 main.py --once
python3 main.py
```

## Test

```bash
python3 -m pytest -q
```
