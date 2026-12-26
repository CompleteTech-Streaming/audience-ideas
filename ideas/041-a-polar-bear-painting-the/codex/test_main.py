import importlib.util
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).parent
spec = importlib.util.spec_from_file_location("bear_scene", HERE / "main.py")
scene = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scene)
ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")


def test_frames_fit_and_change_colour():
    frames = [scene.render(i) for i in range(3)]
    assert len(set(frames)) == 3
    for frame in frames:
        lines = ANSI.sub("", frame).splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert "PAINTING THE NORTHERN LIGHTS" in frame
        assert "\x1b[38;5;" in frame
    assert len({ANSI.sub("", frame) for frame in frames}) == 1


def test_once_runs_and_prints_picture():
    result = subprocess.run([sys.executable, str(HERE / "main.py"), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert result.stdout == scene.render() + "\n"
    assert not result.stderr


def test_interrupt_restores_cursor(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["main.py"])
    def interrupt(_):
        raise KeyboardInterrupt
    monkeypatch.setattr(scene.time, "sleep", interrupt)
    scene.main()
    assert capsys.readouterr().out.endswith(scene.RESET + "\x1b[?25h\n")
