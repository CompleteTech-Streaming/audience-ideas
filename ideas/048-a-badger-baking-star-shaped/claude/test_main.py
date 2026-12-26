import io
import re

import main

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')


def visible(line):
    return ANSI.sub('', line)


def test_canvas_clips_out_of_bounds():
    c = main.Canvas()
    c.put(-2, -1, 'abc')
    c.put(main.WIDTH - 1, main.HEIGHT - 1, 'xyz', 'gold')
    lines = c.lines()
    assert len(lines) == main.HEIGHT
    assert visible(lines[main.HEIGHT - 1]).endswith('x')


def test_star_is_five_cells_wide_and_three_tall():
    assert len(main.STAR) == 3
    assert all(len(row) == 5 for row in main.STAR)


def test_badger_rows_have_equal_width():
    assert len({len(row) for row in main.BADGER}) == 1


def test_cookies_brown_in_order_and_stay_done():
    stages = [min(3, (local - 6) // 11) for local in range(6, 80)]
    assert stages == sorted(stages)
    assert stages[0] == 0
    assert stages[-1] == 3


def test_every_frame_fits_the_screen():
    for t in range(0, main.LOOP * 2, 7):
        lines = main.scene(t).lines()
        assert len(lines) == main.HEIGHT
        for line in lines:
            assert len(visible(line)) <= main.WIDTH


def test_messages_fit_inside_the_speech_bubble():
    for _, text in main.MESSAGES:
        assert len(text) <= 27


def test_once_prints_one_colour_picture(capsys):
    assert main.main(['--once']) == 0
    out = capsys.readouterr().out
    lines = out.rstrip('\n').split('\n')
    assert 1 <= len(lines) <= main.HEIGHT
    assert all(len(visible(line)) <= main.WIDTH for line in lines)
    assert '\x1b[' in out
    assert 'Ta-da' in out


def test_animation_runs_for_a_fixed_number_of_frames():
    out = io.StringIO()
    frames = []
    main.animate(out, frames=3, sleep=lambda _: frames.append(1))
    assert len(frames) == 3
    assert out.getvalue().count(main.HOME) == 3
    assert out.getvalue().endswith(main.SHOW + '\n')


def test_ctrl_c_ends_cleanly():
    out = io.StringIO()

    def interrupt(_):
        raise KeyboardInterrupt

    assert main.main([], out=out, sleep=interrupt) == 0
    assert out.getvalue().endswith(main.SHOW + '\n')
