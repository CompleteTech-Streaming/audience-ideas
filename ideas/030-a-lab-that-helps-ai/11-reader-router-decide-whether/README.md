# Reader Router

Part of **A lab that helps AI understand video**: classifies a captured text page as `prose`, `code`, `table`, or `hex`, routes it to a fitting text reader (`FlowReader`, `AstReader`, `GridReader`, or `ByteReader`), and explains the choice.

## Run

```bash
../py ideas/030-a-lab-that-helps-ai/11-reader-router-decide-whether/main.py
../py ideas/030-a-lab-that-helps-ai/11-reader-router-decide-whether/main.py --once
```

## Test

```bash
../py -m pytest ideas/030-a-lab-that-helps-ai/11-reader-router-decide-whether -q
```
