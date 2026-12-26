import importlib.util
import pathlib
import re
import signal
import subprocess
import sys
import time

PATH = pathlib.Path(__file__).with_name("main.py")
spec = importlib.util.spec_from_file_location("snowmen", PATH)
snowmen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(snowmen)
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")


def test_frames_fit_and_animate():
    pictures = [snowmen.frame(i) for i in range(12)]
    assert len(set(pictures)) > 1
    for picture in pictures:
        lines = ANSI.sub("", picture).splitlines()
        assert len(lines) <= 18
        assert max(map(len, lines)) <= 60
        assert "SNOWFALL SERENADE" in picture
        assert "\x1b[38;5;" in picture


def test_once_prints_a_picture_and_exits():
    result = subprocess.run([sys.executable, str(PATH), "--once"],
                            capture_output=True, text=True, timeout=2, check=True)
    assert result.stdout == snowmen.frame() + "\n"
    assert not result.stderr


def test_interrupt_restores_cursor():
    process = subprocess.Popen([sys.executable, str(PATH)], stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE)
    try:
        time.sleep(0.2)
        process.send_signal(signal.SIGINT)
        out, err = process.communicate(timeout=2)
        assert process.returncode == 0
        assert b"\x1b[?25h" in out
        assert not err
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()
