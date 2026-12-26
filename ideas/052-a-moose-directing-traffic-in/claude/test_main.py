import contextlib
import io
import re
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import main  # noqa: E402

ANSI = re.compile(r'\x1b\[[0-9;?]*[A-Za-z]')
HERE = Path(__file__).resolve().parent


def visible(text):
    return ANSI.sub('', text)


class SceneTests(unittest.TestCase):
    def test_render_fits_60_by_18(self):
        scene = main.Scene(seed=3)
        for _ in range(120):
            scene.step()
            lines = visible(scene.render()).split('\n')
            self.assertEqual(len(lines), main.HEIGHT)
            self.assertLessEqual(max(len(line) for line in lines), main.WIDTH)

    def test_snow_stays_inside_the_frame(self):
        scene = main.Scene(seed=5)
        for _ in range(300):
            scene.step()
            for flake in scene.flakes:
                self.assertTrue(0 <= flake.x < main.WIDTH)
                self.assertLess(flake.y, main.HEIGHT)

    def test_cars_never_overlap_in_a_lane(self):
        scene = main.Scene(seed=11)
        for _ in range(600):
            scene.step()
            for lane in (1, -1):
                cars = sorted(scene.traffic.cars_on(lane), key=lambda c: c.x)
                for behind, ahead in zip(cars, cars[1:]):
                    self.assertLessEqual(behind.x + main.CAR_LEN, ahead.x)

    def test_cars_leave_the_screen(self):
        scene = main.Scene(seed=2)
        for _ in range(400):
            scene.step()
        for car in scene.traffic.cars:
            self.assertFalse(car.gone())
        self.assertLess(len(scene.traffic.cars), 20)

    def test_stopped_eastbound_car_waits_at_the_line(self):
        traffic = main.Traffic(mock.Mock())
        car = main.Car(1, main.EAST_LINE - main.CAR_LEN, 'red')
        traffic.cars = [car]
        for _ in range(5):
            traffic.step(stopped_lane=1)
        self.assertEqual(car.x, main.EAST_LINE - main.CAR_LEN)

    def test_stopped_westbound_car_waits_at_the_line(self):
        traffic = main.Traffic(mock.Mock())
        car = main.Car(-1, main.WEST_LINE, 'blue')
        traffic.cars = [car]
        for _ in range(5):
            traffic.step(stopped_lane=-1)
        self.assertEqual(car.x, main.WEST_LINE)

    def test_car_already_past_the_line_keeps_going(self):
        traffic = main.Traffic(mock.Mock())
        car = main.Car(1, main.EAST_LINE + 2, 'green')
        traffic.cars = [car]
        traffic.step(stopped_lane=1)
        self.assertEqual(car.x, main.EAST_LINE + 3)

    def test_moving_lane_is_not_held_by_the_line(self):
        traffic = main.Traffic(mock.Mock())
        car = main.Car(1, main.EAST_LINE - main.CAR_LEN, 'red')
        traffic.cars = [car]
        traffic.step(stopped_lane=-1)
        self.assertEqual(car.x, main.EAST_LINE - main.CAR_LEN + 1)

    def test_signal_alternates_between_lanes(self):
        scene = main.Scene(seed=1)
        self.assertEqual(scene.signal_text(), 'E STOP')
        scene.tick = main.HOLD_TICKS
        self.assertEqual(scene.signal_text(), 'W STOP')
        scene.tick = 2 * main.HOLD_TICKS
        self.assertEqual(scene.signal_text(), 'E STOP')

    def test_canvas_ignores_writes_outside_the_frame(self):
        canvas = main.Canvas()
        canvas.put(-3, -1, 'abc', 'red')
        canvas.put(main.WIDTH - 1, main.HEIGHT - 1, 'xyz', 'red')
        self.assertEqual(canvas.cells[main.HEIGHT - 1][main.WIDTH - 1][0], 'x')


class OnceTests(unittest.TestCase):
    def test_once_prints_one_coloured_picture(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main.main(['--once'])
        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertIn('\x1b[38;5;', text)
        lines = visible(text).rstrip('\n').split('\n')
        self.assertEqual(len(lines), main.HEIGHT)
        self.assertTrue(all(len(line) <= main.WIDTH for line in lines))
        self.assertIn('STOP', text)

    def test_once_runs_as_a_script_and_ends_quickly(self):
        result = subprocess.run(
            [sys.executable, str(HERE / 'main.py'), '--once'],
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(result.stdout.rstrip('\n').split('\n')), main.HEIGHT)


class AnimationTests(unittest.TestCase):
    def test_ctrl_c_ends_the_animation_cleanly(self):
        calls = {'n': 0}

        def fake_sleep(_seconds):
            calls['n'] += 1
            if calls['n'] == 3:
                raise KeyboardInterrupt

        out = io.StringIO()
        with mock.patch.object(main.time, 'sleep', side_effect=fake_sleep), \
                contextlib.redirect_stdout(out):
            code = main.animate(seed=4)
        self.assertEqual(code, 0)
        self.assertEqual(calls['n'], 3)
        self.assertIn(main.SHOW_CURSOR, out.getvalue())
        self.assertTrue(out.getvalue().endswith('\n'))


if __name__ == '__main__':
    unittest.main()
