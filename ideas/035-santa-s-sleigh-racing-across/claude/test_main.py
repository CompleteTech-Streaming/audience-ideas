import io
import random
import re
import subprocess
import sys
from pathlib import Path

import main

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
HERE = Path(__file__).resolve().parent


def plain(text):
    return ANSI.sub("", text)


def test_sprites_have_matching_row_widths():
    reindeer = [main.REINDEER_BODY + (legs,) for legs in main.REINDEER_LEGS]
    for sprite in [main.SLEIGH, *reindeer]:
        widths = {len(text) for text, _ in sprite}
        assert len(widths) == 1
        for text, colours in sprite:
            assert len(colours) == len(text)


def test_every_scene_fits_the_grid():
    for tick in range(0, 300, 5):
        canvas = main.draw_scene(tick)
        assert len(canvas) == main.HEIGHT
        assert all(len(row) == main.WIDTH for row in canvas)


def test_rendered_frames_fit_60_by_18():
    for tick in range(0, 300, 7):
        lines = plain(main.render(main.draw_scene(tick))).split("\n")
        assert len(lines) == 18
        assert max(len(line) for line in lines) <= 60


def test_sleigh_path_enters_from_left_and_leaves_right():
    assert main.sleigh_x(0) == -main.TRAIN_WIDTH
    assert main.sleigh_x(main.WIDTH + main.TRAIN_WIDTH - 1) == main.WIDTH - 1


def test_sleigh_and_reindeer_are_drawn_at_once_tick():
    text = plain(main.render(main.draw_scene(main.ONCE_TICK)))
    assert "▟██▙" in text
    assert "(◕‿◕)" in text
    assert text.count("(oo)") == main.REINDEER_COUNT


def test_partly_off_screen_sprites_do_not_crash():
    for tick in range(0, main.WIDTH + main.TRAIN_WIDTH):
        main.draw_scene(tick)


def test_put_ignores_cells_outside_the_grid():
    canvas = main.blank_canvas()
    main.put(canvas, -1, 0, "x")
    main.put(canvas, main.WIDTH, 0, "x")
    main.put(canvas, 0, main.HEIGHT, "x")
    assert plain(main.render(canvas)).count("x") == 0


def test_city_reaches_the_edges_and_is_deterministic():
    # Buildings may run past the right edge; draw_city clips them there.
    assert max(x for x, _, _, _ in main.CITY) >= main.WIDTH - 1
    assert min(x for x, _, _, _ in main.CITY) == 0
    assert all(0 <= y < main.HEIGHT - 1 for _, y, _, _ in main.CITY)
    assert main.build_city(random.Random(main.SEED)) == main.CITY


def test_each_line_ends_with_reset():
    for line in main.render(main.draw_scene(main.ONCE_TICK)).split("\n"):
        assert line.endswith(main.RESET)


def test_once_prints_one_coloured_picture():
    out = io.StringIO()
    assert main.main(["--once"], out=out) == 0
    text = out.getvalue()
    assert "\x1b[" in text
    lines = plain(text).rstrip("\n").split("\n")
    assert len(lines) <= 18
    assert max(len(line) for line in lines) <= 60


def test_once_runs_as_a_script():
    result = subprocess.run(
        [sys.executable, str(HERE / "main.py"), "--once"],
        capture_output=True,
        text=True,
        timeout=10,
    )
    assert result.returncode == 0
    lines = plain(result.stdout).rstrip("\n").split("\n")
    assert len(lines) <= 18
    assert max(len(line) for line in lines) <= 60


def test_ctrl_c_ends_the_animation_and_restores_the_cursor(monkeypatch):
    calls = []

    def fake_sleep(seconds):
        calls.append(seconds)
        if len(calls) == 3:
            raise KeyboardInterrupt

    monkeypatch.setattr(main.time, "sleep", fake_sleep)
    out = io.StringIO()
    assert main.main([], out=out) == 0
    assert len(calls) == 3
    assert "\x1b[?25h" in out.getvalue()
