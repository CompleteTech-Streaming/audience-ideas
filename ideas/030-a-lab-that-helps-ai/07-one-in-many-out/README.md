# One in, many out

Part of **A lab that helps AI understand video**.

Shows why decoding a video **once** and splitting it into three sizes (`1080p`, `720p`, `360p`) beats decoding the same video **three separate times**, with the work counted live in a 60x18 terminal view.

## Run

```bash
python3 main.py          # live animation (Ctrl+C to quit)
python3 main.py --once   # single finished frame
```

## Test

```bash
python3 -m pytest -q
```
