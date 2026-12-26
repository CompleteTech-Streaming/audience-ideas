import io
import pathlib
import re
import subprocess
import sys

import main as m

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
MAIN = pathlib.Path(__file__).with_name("main.py")


def plain(line):
    return ANSI.sub("", line)


def test_thaw_is_frozen_then_thaws_then_flows():
    assert m.thaw_level(0) == 0.0
    assert m.thaw_level(2) == 0.0
    assert 0.0 < m.thaw_level(8) < 1.0
    assert m.thaw_level(8) < m.thaw_level(12) < m.thaw_level(15)
    assert m.thaw_level(18) == 1.0


def test_thaw_stays_in_range_and_loops():
    for i in range(3000):
        t = i / 10
        v = m.thaw_level(t)
        assert 0.0 <= v <= 1.0
        assert abs(v - m.thaw_level(t + m.CYCLE)) < 1e-9


def test_every_frame_is_60_by_18():
    for level in (0.0, 0.2, 0.5, 0.9, 1.0):
        for tick in (0, 1, 7, 100):
            lines = m.render_lines(level, tick)
            assert len(lines) == 18
            for line in lines:
                assert len(plain(line)) == 60


def test_frozen_frame_has_ice_but_no_water():
    text = "\n".join(plain(line) for line in m.render_lines(0.0, 0))
    assert "▓" in text or "▲" in text
    assert "•" not in text


def test_flowing_frame_has_coloured_water():
    lines = m.render_lines(1.0, 0)
    joined = "\n".join(lines)
    assert "•" in joined
    assert m.WATER in joined
    assert "flowing again" in plain(lines[16])


def test_water_grows_as_the_fountain_thaws():
    def water_cells(level):
        return sum(plain(line).count("•") for line in m.render_lines(level, 0))

    assert water_cells(0.0) == 0
    assert 0 < water_cells(0.6) < water_cells(1.0)


def test_once_prints_one_picture(capsys):
    assert m.main(["--once"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 18
    assert all(len(plain(line)) <= 60 for line in lines)
    assert any("\x1b[" in line for line in lines)


def test_once_runs_as_a_program_and_ends():
    result = subprocess.run(
        [sys.executable, str(MAIN), "--once"],
        capture_output=True, text=True, timeout=20,
    )
    assert result.returncode == 0
    assert "THE FROZEN FOUNTAIN" in plain(result.stdout)


def test_animation_stops_after_given_frames():
    out = io.StringIO()
    assert m.animate(out, frames=3, sleep=lambda s: None) == 0
    text = out.getvalue()
    assert text.count(m.HOME) == 3
    assert text.endswith(m.SHOW_CURSOR + "\n")


def test_ctrl_c_ends_cleanly_and_restores_cursor():
    out = io.StringIO()
    calls = []

    def fake_sleep(seconds):
        calls.append(seconds)
        if len(calls) == 2:
            raise KeyboardInterrupt

    assert m.animate(out, sleep=fake_sleep) == 0
    assert len(calls) == 2
    assert out.getvalue().endswith(m.SHOW_CURSOR + "\n")
