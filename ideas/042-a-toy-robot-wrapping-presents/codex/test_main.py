import importlib.util
from pathlib import Path
import re
import subprocess
import sys

SCRIPT = Path(__file__).with_name("main.py")
spec = importlib.util.spec_from_file_location("wrapping_robot", SCRIPT)
robot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(robot)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_terminal_and_change():
    frames = [robot.picture(i) for i in range(4)]
    assert len(set(frames)) > 1
    for scene in frames + [robot.picture(finished=True)]:
        lines = ANSI.sub("", scene).splitlines()
        assert len(lines) <= 18
        assert max(map(len, lines)) <= 60
        assert "♥" in scene


def test_once_prints_finished_color_picture():
    result = subprocess.run([sys.executable, str(SCRIPT), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert result.stdout == robot.picture(finished=True) + "\n"
    assert "\x1b[" in result.stdout
    assert "╲♡╱" in result.stdout
    assert not result.stderr


def test_interrupt_restores_cursor(monkeypatch, capsys):
    def interrupt(_):
        raise KeyboardInterrupt
    monkeypatch.setattr(robot.time, "sleep", interrupt)
    robot.main([])
    assert capsys.readouterr().out.endswith("\x1b[0m\x1b[?25h\n")
