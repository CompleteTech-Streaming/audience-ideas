# Crop Planner

Part of **A lab that helps AI understand video** (`05-crop-planner-draw-a`).

Draws a bounding box on a `1920x1080` video frame preview and converts it into `top`, `bottom`, `left`, and `right` crop margins that are always even integers and clamped inside the frame.

## Run

```bash
# Animated 60x18 terminal scene (Ctrl+C to quit)
../py ideas/030-a-lab-that-helps-ai/05-crop-planner-draw-a/main.py

# Single colored frame
../py ideas/030-a-lab-that-helps-ai/05-crop-planner-draw-a/main.py --once

# Run tests
../py -m pytest ideas/030-a-lab-that-helps-ai/05-crop-planner-draw-a -q
```
