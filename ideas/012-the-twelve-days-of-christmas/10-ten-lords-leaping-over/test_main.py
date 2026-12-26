import importlib.util
from pathlib import Path
import re
import signal
import subprocess
import sys

PATH = Path(__file__).with_name("main.py")
spec = importlib.util.spec_from_file_location("lords", PATH)
lords = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lords)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_have_ten_lords():
    frames = [lords.frame(i) for i in range(4)]
    assert frames[0] != frames[2]
    for frame in frames:
        lines = ANSI.sub("", frame).splitlines()
        assert len(lines) == 18
        assert all(len(line) <= 60 for line in lines)
        assert sum(line.count("_o_") for line in lines) == 10
        assert "over the hedge" in lines[-1]


def test_once_is_coloured_and_finishes():
    result = subprocess.run([sys.executable, str(PATH), "--once"], capture_output=True, text=True, timeout=2, check=True)
    assert "\x1b[" in result.stdout
    assert len(ANSI.sub("", result.stdout).splitlines()) == 18
    assert not result.stderr


def test_interrupt_restores_cursor():
    process = subprocess.Popen([sys.executable, "-u", str(PATH)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        # Wait until the animation has actually started before interrupting it.
        assert process.stdout.read(6) == b"\x1b[?25l"
        process.send_signal(signal.SIGINT)
        out, err = process.communicate(timeout=2)
        assert process.returncode == 0
        assert b"\x1b[?25h" in out
        assert not err
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
