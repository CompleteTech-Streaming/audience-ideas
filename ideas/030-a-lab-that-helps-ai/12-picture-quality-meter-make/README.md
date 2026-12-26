# Picture Quality Meter

A 60x18 terminal scene that generates 16x16 synthetic test images in memory (`Gradient`, `Rings`, `Checker`, `Noise`), compresses them at 7 quality levels using a 4x4 Walsh-Hadamard transform + frequency-weighted quantization + `zlib`, and plots the resulting **PSNR (dB) vs. Compressed Size (B)** rate-distortion trade-off curve alongside a live half-block preview.

## Run

```bash
../py ideas/030-a-lab-that-helps-ai/12-picture-quality-meter-make/main.py
../py ideas/030-a-lab-that-helps-ai/12-picture-quality-meter-make/main.py --once
```

Press `Ctrl+C` to exit the animation cleanly.

## Test

```bash
../py -m pytest ideas/030-a-lab-that-helps-ai/12-picture-quality-meter-make -q
```
