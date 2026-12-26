import io
import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import main  # noqa: E402

ANSI = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]")


def text(frame):
    return "\n".join("".join(c[0] for c in row) for row in main.render(frame))


@pytest.mark.parametrize("frame", range(main.CYCLE + 1))
def test_every_frame_fits(frame):
    canvas = main.render(frame)
    assert len(canvas) == main.HEIGHT <= 18
    assert all(len(row) == main.WIDTH <= 60 for row in canvas)


def test_hat_is_tipped_then_put_back():
    poses = [main.pose(f) for f in range(main.CYCLE)]
    assert {p[0] for p in poses} == {"rest", "hold", "tip"}
    assert main.pose(0) == main.pose(main.CYCLE) == main.pose(main.CYCLE - 1)


def test_greeting_only_while_tipping():
    assert "Happy holidays!" not in text(0)
    assert "Happy holidays!" in text(28)


def test_put_ignores_off_canvas():
    canvas = main.render(0)
    main.put(canvas, -5, -1, "xxx", 1)
    main.put(canvas, main.WIDTH - 1, main.HEIGHT, "xxx", 1)
    main.put(canvas, main.WIDTH - 1, 0, "xxx", 1)
    assert all(len(row) == main.WIDTH for row in canvas)


def test_ctrl_c_restores_terminal():
    out = io.StringIO()

    def interrupt(_):
        raise KeyboardInterrupt

    main.animate(out, sleep=interrupt)
    assert out.getvalue().endswith("\x1b[?7h\x1b[?25h\x1b[?1049l")


def test_once():
    run = subprocess.run([sys.executable, main.__file__, "--once"], capture_output=True,
                         text=True, encoding="utf-8", timeout=2)
    assert run.returncode == 0
    assert "\x1b[38;5;" in run.stdout
    lines = ANSI.sub("", run.stdout).splitlines()
    assert len(lines) <= 18 and all(len(line) <= 60 for line in lines)
