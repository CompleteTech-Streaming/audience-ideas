# QA Bench #15: Jack-in-the-Box Quality Checker

A 60x18 ANSI terminal animation for **Inside Santa's workshop**.

A North Pole quality-checker elf winds up, tests the latch, and inspects spring-loaded jack-in-the-box toys (Jester, Snowman, and Reindeer) against a live QA checklist.

## Run

```bash
../py ideas/045-inside-santa-s-workshop/15-a-quality-checker-testing/main.py
```

Press `Ctrl+C` to exit cleanly.

Print one finished colour frame and exit:

```bash
../py ideas/045-inside-santa-s-workshop/15-a-quality-checker-testing/main.py --once
```

## Test

```bash
../py -m pytest ideas/045-inside-santa-s-workshop/15-a-quality-checker-testing -q
```
