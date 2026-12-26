#!/usr/bin/env python3
"""A moose directs traffic past a roadside in a snowstorm, drawn with text and colour."""
import argparse
import random
import sys
import time

WIDTH, HEIGHT = 60, 18
FRAME_SECONDS = 0.12
HOLD_TICKS = 30          # how long each lane stays stopped
ONCE_TICKS = 45          # how far the scene runs before --once prints it

RESET = '\x1b[0m'
HIDE_CURSOR, SHOW_CURSOR = '\x1b[?25l', '\x1b[?25h'
HOME, CLEAR = '\x1b[H', '\x1b[2J'
COLOURS = {
    'snow': '\x1b[38;5;255m', 'flake': '\x1b[38;5;153m',
    'moose': '\x1b[38;5;94m', 'antler': '\x1b[38;5;180m',
    'nose': '\x1b[38;5;217m', 'stop': '\x1b[38;5;196m',
    'go': '\x1b[38;5;46m', 'text': '\x1b[38;5;231m',
    'road': '\x1b[38;5;245m', 'dash': '\x1b[38;5;226m',
    'kerb': '\x1b[38;5;252m', 'ground': '\x1b[38;5;153m',
    'tree': '\x1b[38;5;28m', 'trunk': '\x1b[38;5;94m',
    'red': '\x1b[38;5;203m', 'blue': '\x1b[38;5;39m',
    'yellow': '\x1b[38;5;220m', 'green': '\x1b[38;5;40m',
    'purple': '\x1b[38;5;135m',
}
CAR_COLOURS = ['red', 'blue', 'yellow', 'green', 'purple']
CAR_BODY = '▟███▙'
CAR_LEN = len(CAR_BODY)

MOOSE = [
    r" \ \      / / ",
    r"  \ \____/ /  ",
    r"   \_(oo)_/   ",
    r"     (__)      ",
    r"    /|  |\     ",
    r"   / |  | \    ",
    r"     |  |      ",
    r"    /_/  \_\   ",
]
MOOSE_W = max(len(row) for row in MOOSE)
MOOSE_X, MOOSE_Y = 17, 2
TREE = ["  ^  ", " /^\\ ", "/^^^\\", "  |  "]
SIGN_W = 8

# Cars in the lane that is stopped halt at these columns.
EAST_LINE = MOOSE_X - 2                 # eastbound front must stay at or before this
WEST_LINE = MOOSE_X + MOOSE_W + 1       # westbound back must stay at or after this
LANE_ROWS = {1: 11, -1: 13}             # eastbound row, westbound row
DIVIDER_ROW, KERB_TOP, GROUND_TOP = 12, 10, 15


class Canvas:
    def __init__(self):
        self.cells = [[(' ', 'snow') for _ in range(WIDTH)] for _ in range(HEIGHT)]

    def put(self, x, y, text, colour='snow'):
        for dx, char in enumerate(text):
            if 0 <= x + dx < WIDTH and 0 <= y < HEIGHT and char != ' ':
                self.cells[y][x + dx] = (char, colour)

    def render(self):
        lines = []
        for row in self.cells:
            line, previous = [], None
            for char, colour in row:
                if colour != previous:
                    line.append(COLOURS[colour])
                    previous = colour
                line.append(char)
            lines.append(''.join(line).rstrip() + RESET)
        return '\n'.join(lines)


class Flake:
    def __init__(self, rng, start_top=True):
        self.rng = rng
        self.x = rng.uniform(0, WIDTH)
        self.y = rng.uniform(-HEIGHT, HEIGHT) if start_top else rng.uniform(0, HEIGHT)
        self.speed = rng.uniform(0.25, 0.7)

    def step(self, wind):
        self.y += self.speed
        self.x = (self.x + wind + self.rng.uniform(-0.15, 0.15)) % WIDTH
        if self.y >= HEIGHT:
            self.y = self.rng.uniform(-4, 0)
            self.x = self.rng.uniform(0, WIDTH)


class Car:
    def __init__(self, lane, x, colour):
        self.lane = lane
        self.x = x
        self.colour = colour

    @property
    def front(self):
        return self.x + CAR_LEN

    def gone(self):
        return self.x >= WIDTH if self.lane == 1 else self.x + CAR_LEN <= 0


class Traffic:
    def __init__(self, rng):
        self.rng = rng
        self.cars = []

    def stopped_lane(self, tick):
        # Lane 1 (eastbound) is stopped in even holds, lane -1 in odd holds.
        return 1 if (tick // HOLD_TICKS) % 2 == 0 else -1

    def spawn(self):
        for lane in (1, -1):
            if self.rng.random() > 0.12:
                continue
            if lane == 1:
                clear = all(c.x > CAR_LEN + 1 for c in self.cars if c.lane == 1)
                start = -CAR_LEN
            else:
                clear = all(c.x < WIDTH - CAR_LEN - 1 for c in self.cars if c.lane == -1)
                start = WIDTH
            if clear:
                self.cars.append(Car(lane, start, self.rng.choice(CAR_COLOURS)))

    def step(self, stopped_lane):
        for lane in (1, -1):
            # Front-most car first, so each car can see the one in front of it.
            lane_cars = sorted((c for c in self.cars if c.lane == lane), key=lambda c: -lane * c.x)
            leader = None
            for car in lane_cars:
                new_x = car.x + lane
                blocked = False
                if lane == stopped_lane:
                    if lane == 1 and car.front <= EAST_LINE and new_x + CAR_LEN > EAST_LINE:
                        blocked = True
                    if lane == -1 and car.x >= WEST_LINE and new_x < WEST_LINE:
                        blocked = True
                if leader is not None:
                    if lane == 1 and new_x + CAR_LEN >= leader.x:
                        blocked = True
                    if lane == -1 and new_x <= leader.front:
                        blocked = True
                if blocked:
                    new_x = car.x
                car.x = new_x
                leader = car
        self.cars = [c for c in self.cars if not c.gone()]

    def cars_on(self, lane):
        return [c for c in self.cars if c.lane == lane]


class Scene:
    def __init__(self, seed=52):
        self.rng = random.Random(seed)
        self.tick = 0
        self.flakes = [Flake(self.rng) for _ in range(40)]
        self.traffic = Traffic(self.rng)

    def step(self):
        wind = 0.3 + 0.2 * (1 + ((self.tick // 25) % 3 - 1))
        for flake in self.flakes:
            flake.step(wind)
        self.traffic.spawn()
        self.traffic.step(self.traffic.stopped_lane(self.tick))
        self.tick += 1

    def signal_text(self):
        return 'E STOP' if self.traffic.stopped_lane(self.tick) == 1 else 'W STOP'

    def draw(self):
        canvas = Canvas()
        for flake in self.flakes:
            x, y = int(flake.x), int(flake.y)
            if 0 <= y < HEIGHT and 0 <= x < WIDTH:
                canvas.put(x, y, '*' if flake.speed > 0.5 else '.', 'flake' if flake.speed > 0.5 else 'snow')
        self._draw_scenery(canvas)
        self._draw_road(canvas)
        for lane in (1, -1):
            for car in self.traffic.cars_on(lane):
                canvas.put(car.x, LANE_ROWS[lane], CAR_BODY, car.colour)
        self._draw_moose(canvas)
        return canvas

    def render(self):
        return self.draw().render()

    def _draw_scenery(self, canvas):
        for x0 in (1, WIDTH - 6):
            for dy, row in enumerate(TREE):
                canvas.put(x0, KERB_TOP - len(TREE) + dy, row, 'tree')
        for y in range(GROUND_TOP, HEIGHT):
            for x in range(WIDTH):
                if (x * 7 + y * 3) % 9 == 0:
                    canvas.put(x, y, '▒', 'ground')
                elif (x + y) % 5 == 0:
                    canvas.put(x, y, '.', 'ground')

    def _draw_road(self, canvas):
        canvas.put(0, KERB_TOP, '_' * WIDTH, 'kerb')
        for x in range(0, WIDTH, 6):
            canvas.put(x, DIVIDER_ROW, '== ', 'dash')
        canvas.put(0, KERB_TOP + 4, '▔' * WIDTH, 'kerb')

    def _draw_moose(self, canvas):
        for dy, row in enumerate(MOOSE):
            for dx, char in enumerate(row):
                if char == ' ':
                    continue
                colour = 'antler' if dy < 2 else 'nose' if char == 'o' else 'moose'
                canvas.put(MOOSE_X + dx, MOOSE_Y + dy, char, colour)
        bob = (self.tick // 4) % 2
        sign_x = MOOSE_X + MOOSE_W + 2
        sign_y = MOOSE_Y + bob
        canvas.put(sign_x - 1, sign_y + 1, '=', 'antler')
        canvas.put(sign_x, sign_y, '+' + '-' * (SIGN_W - 2) + '+', 'text')
        canvas.put(sign_x, sign_y + 1, '|' + f'{self.signal_text():^{SIGN_W - 2}}' + '|', 'stop')
        canvas.put(sign_x, sign_y + 2, '+' + '-' * (SIGN_W - 2) + '+', 'text')


def animate(seed=52):
    scene = Scene(seed)
    out = sys.stdout
    out.write(HIDE_CURSOR + CLEAR)
    try:
        while True:
            out.write(HOME + scene.render())
            out.flush()
            scene.step()
            time.sleep(FRAME_SECONDS)
    except KeyboardInterrupt:
        pass
    finally:
        out.write(RESET + SHOW_CURSOR + '\n')
        out.flush()
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--once', action='store_true', help='print one picture and exit')
    args = parser.parse_args(argv)
    if args.once:
        scene = Scene()
        for _ in range(ONCE_TICKS):
            scene.step()
        print(scene.render())
        return 0
    return animate()


if __name__ == '__main__':
    sys.exit(main())
