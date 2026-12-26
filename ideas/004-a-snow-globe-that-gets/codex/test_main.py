import random
import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def test_once_is_coloured_and_fits():
    result = subprocess.run([sys.executable, str(Path(main.__file__)), '--once'],
                            capture_output=True, text=True, timeout=2, check=True)
    assert '\x1b[9' in result.stdout
    lines = ANSI.sub('', result.stdout).splitlines()
    assert len(lines) <= 18
    assert all(len(line) <= 60 for line in lines)
    assert 'SNOW GLOBE' in lines[0]
    assert 'LET IT SNOW' in '\n'.join(lines)


def test_snow_stays_in_glass_and_settles():
    rng = random.Random(42)
    flakes = main.new_snow(rng)
    for tick in range(1, 100):
        before = [flake[1] for flake in flakes]
        main.advance(flakes, tick, rng)
        for (x, y, _), old_y in zip(flakes, before):
            left, right = main.GLASS[round(y)]
            assert left <= x <= right
            assert old_y <= y <= 13
    assert all(flake[1] == 13 for flake in flakes)
    main.advance(flakes, 100, rng)
    assert any(flake[1] < 13 for flake in flakes)


def test_frame_status():
    assert 'shake!' in ANSI.sub('', main.render([], shaking=True))
    assert 'softly settling' in ANSI.sub('', main.render([]))
