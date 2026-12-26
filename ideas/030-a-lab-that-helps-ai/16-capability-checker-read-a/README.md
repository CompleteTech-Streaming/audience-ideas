# Capability Checker (AI Video Lab)

Checks a made-up list of GPU video hardware profiles (`gpu_profiles.json`) against AI Video Lab format requirements, reporting whether each format can be decoded and encoded and giving a clear reason for every `NO`.

## Run

```bash
../py ideas/030-a-lab-that-helps-ai/16-capability-checker-read-a/main.py
```

Single 60x18 snapshot:

```bash
../py ideas/030-a-lab-that-helps-ai/16-capability-checker-read-a/main.py --once
```

## Test

```bash
../py -m pytest ideas/030-a-lab-that-helps-ai/16-capability-checker-read-a -q
```
