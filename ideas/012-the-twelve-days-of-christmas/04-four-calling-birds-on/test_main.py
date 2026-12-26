import importlib.util
import re
import subprocess
import sys
from pathlib import Path
from unittest import mock

PATH = Path(__file__).with_name("main.py")
spec = importlib.util.spec_from_file_location("birds", PATH)
birds = importlib.util.module_from_spec(spec)
spec.loader.exec_module(birds)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_contain_four_birds():
    for frame in range(2):
        scene = ANSI.sub("", birds.picture(frame))
        lines = scene.splitlines()
        assert len(lines) <= 18
        assert all(len(line) <= 60 for line in lines)
        assert scene.count("(o >") == 4
    assert birds.picture(0) != birds.picture(1)
    assert birds.picture(2) == birds.picture(0)


def test_once_is_coloured_and_finishes():
    result = subprocess.run([sys.executable, str(PATH), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert "\x1b[" in result.stdout
    assert ANSI.sub("", result.stdout).count("(o >") == 4
    assert not result.stderr


def test_interrupt_restores_cursor(capsys):
    with mock.patch.object(birds.time, "sleep", side_effect=KeyboardInterrupt):
        birds.main([])
    output = capsys.readouterr().out
    assert "\033[?25l" in output
    assert output.endswith("\033[?25h\n")
