# A moose directing traffic in a snowstorm

A friendly moose stands at the roadside in the snow, holding up a sign.
Every few seconds the sign switches between `E STOP` and `W STOP`, and the
cars in that lane wait at the moose while the other lane keeps moving.

Standard library only. Needs a terminal of at least 60 by 18 characters.

    python3 main.py          the animation, Ctrl+C ends it
    python3 main.py --once   one coloured picture, then exits

Run the tests with:

    python3 -m pytest -q

The tests never start the animation.
