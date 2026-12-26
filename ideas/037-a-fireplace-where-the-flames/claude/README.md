# A fireplace where the flames slowly spell "Merry Christmas"

A terminal fireplace. The letters of "Merry Christmas" catch fire one after another, glow for a few seconds, then the fire settles and the message starts again.

    python3 main.py          the animation, Ctrl+C ends it
    python3 main.py --once   one finished picture, then exits

Needs Python 3.12 or newer and a terminal of at least 60 by 18 characters. Standard library only.

Tests: `python3 -m pytest test_main.py -q`
