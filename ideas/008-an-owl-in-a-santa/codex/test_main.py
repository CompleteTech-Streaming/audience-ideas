import importlib.util
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import time

PATH = Path(__file__).with_name("main.py")
spec = importlib.util.spec_from_file_location("owl_scene", PATH)
scene = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scene)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_animate():
    frames = [scene.frame(i) for i in range(12)]
    assert len(set(frames)) > 3
    assert any("-   -" in f for f in frames)
    for picture in frames:
        lines = ANSI.sub("", picture).splitlines()
        assert len(lines) == 18
        assert max(map(len, lines)) <= 60
        assert "Hoo" in picture
        assert "\033[38;5;" in picture


def test_once_finishes_with_colored_picture():
    result = subprocess.run([sys.executable, str(PATH), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert len(ANSI.sub("", result.stdout).splitlines()) == 18
    assert "\033[38;5;" in result.stdout
    assert not result.stderr


def test_interrupt_restores_cursor():
    proc = subprocess.Popen([sys.executable, str(PATH)], stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE)
    try:
        time.sleep(0.2)
        proc.send_signal(signal.SIGINT)
        out, err = proc.communicate(timeout=2)
        assert proc.returncode == 0
        assert b"\x1b[?25h" in out
        assert not err
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
