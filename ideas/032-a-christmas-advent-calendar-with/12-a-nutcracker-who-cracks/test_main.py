import importlib.util
from pathlib import Path
import re
import subprocess
import sys
from unittest import mock

PATH = Path(__file__).with_name("main.py")
spec = importlib.util.spec_from_file_location("nutcracker", PATH)
nutcracker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nutcracker)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_show_the_crack():
    frames = [nutcracker.frame(i) for i in range(4)]
    for frame in frames:
        lines = ANSI.sub("", frame).splitlines()
        assert len(lines) <= 18
        assert max(map(len, lines)) <= 60
    assert len(set(frames)) == 4
    assert "CRACK!" in frames[2]
    assert "A treat for Christmas!" in frames[3]
    assert nutcracker.frame(4) == frames[0]


def test_once_prints_finished_colour_picture():
    result = subprocess.run([sys.executable, str(PATH), "--once"], capture_output=True, text=True, timeout=2, check=True)
    assert "\x1b[" in result.stdout
    assert "A treat for Christmas!" in result.stdout
    assert result.stderr == ""


def test_interrupt_restores_cursor():
    with mock.patch.object(nutcracker.time, "sleep", side_effect=KeyboardInterrupt), mock.patch.object(nutcracker.sys, "stdout") as output:
        nutcracker.main([])
    written = "".join(call.args[0] for call in output.write.call_args_list)
    assert "\033[?25l" in written
    assert "\033[?25h" in written
