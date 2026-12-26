# FFmpeg GPU Command Builder

An interactive 60x18 terminal scene for the AI Video Lab that lets you pick a crop aspect, output size, and GPU codec from a menu, rounds all dimensions and offsets to even numbers, and displays the finished `ffmpeg` command with every option explained (without running it).

## Run

```bash
python3 main.py          # interactive / auto-demo (Q or Ctrl+C to quit)
python3 main.py --once   # print one 60x18 frame and exit
```

## Controls

- `↑` / `↓` (or `Tab` / `Space`): switch menu row (`CROP`, `SIZE`, `CODEC`)
- `←` / `→` (or `1`–`3`): pick an option
- `A`: toggle auto-demo cycling
- `Q` / `Ctrl+C`: quit cleanly
