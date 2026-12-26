# Zero-Copy Explainer

A 60x18 terminal animation comparing two video-AI pipelines:

- **Zero-copy (GPU only):** Video frames decode into GPU VRAM and stay there while the AI Vision model reads them via a pointer (`0 B` moved over PCIe).
- **Copy roundtrip (GPU <-> RAM):** Video frames travel from GPU VRAM to Main Memory (RAM) and back over PCIe (`8.3 MB` each way per 1080p RGBA frame), counting the bytes moved.

## Run

```bash
python3 main.py         # Live 60x18 animation (Ctrl+C to quit)
python3 main.py --once  # Single colored snapshot
pytest -q               # Run tests
```
