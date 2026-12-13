"""Mutation-resistant regression tests for main() in math/Fourier-Series-Visualizer/Fourier-Series-Visualizer.py (R26-T010).

main() takes no arguments, so it has no input to mutate and returns None. Its outside
world, and how these tests control it:
  * input()            - line 29 (menu choice) and line 43 (number of harmonics N): scripted answers
  * time.sleep(0.6)    - line 57: replaced by a recorder
  * numpy, matplotlib  - imported at lines 6-8; fake modules are installed while the module is loaded,
                         so no real figure is created and plt.show() (line 137) never blocks
  * FuncAnimation      - line 136: the fake records the nested update(frame) function, and the tests
                         call update() themselves, so every frame is deterministic

The expected values are literals. The prompts and printed text were copied from the source's
print/input calls; the numbers were calculated with a separate script from the Fourier series
formulas (square: 4/(n*pi); sawtooth: 2*(-1)**(n+1)/(n*pi); triangle: 8*(-1)**((n-1)/2)/(n**2*pi**2))
and are compared to 9 decimal places.

Protected conditions, each tied to a mutant that check.py applies to a TEMPORARY copy:
  * line 111  y += ...   (accumulation)        -> test_square_n2_second_frame_y_is_the_sum_of_both_harmonics
  * line 122  > 300      (buffer boundary)     -> test_wave_keeps_exactly_300_points
  * line 46   < 1        (input boundary)      -> test_n_equals_1_is_accepted
"""

import importlib.util
import io
import math
import os
import sys
import types
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

REAL_SOURCE_PATH = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__), "..", "math", "Fourier-Series-Visualizer", "Fourier-Series-Visualizer.py"
    )
)
# check.py points this at a temporary mutated copy; the repository file is never changed.
SOURCE_PATH = os.environ.get("FOURIER_SOURCE_OVERRIDE") or REAL_SOURCE_PATH

# Source line -> text that must appear on that line (the precondition it establishes). Always checked on the real file.
SOURCE_LINES = {
    15: "def main():",
    29: 'choice = input("\U0001f3af Enter choice (1-4): ").strip()',
    31: 'if choice == "4":',
    35: 'if choice not in ["1", "2", "3"]:',
    43: 'harmonics_in = input("\U0001f4dd Enter number of harmonics (N) (1-50): ").strip()',
    46: "if n_harmonics < 1:",
    49: "if n_harmonics > 50:",
    53: "except ValueError:",
    57: "time.sleep(0.6)",
    76: "circles = []",
    77: "radii_lines = []",
    84: "time_val = 0",
    85: "wave_data = []",
    110: "x += radius * math.cos(n * time_val)",
    111: "y += radius * math.sin(n * time_val)",
    121: "wave_data.insert(0, y)",
    122: "if len(wave_data) > 300:",
    123: "wave_data.pop()",
    131: "time_val += 0.03",
    134: "return [wave_line, connect_line, drawing_point] + circles + radii_lines",
    136: "ani = FuncAnimation(fig, update, frames=400, interval=20, blit=True)",
    137: "plt.show()",
}

RULE = "=" * 58
WELCOME = (
    RULE + "\n"
    + "\U0001f4c8 WELCOME TO FOURIER SERIES VISUALIZER \U0001f4c8\n"
    + RULE + "\n"
    + "Explore how complex waveforms can be approximated using harmonics.\n\n"
)
MENU = (
    RULE + "\n"
    + "Choose a waveform type:\n"
    + "1\ufe0f\u20e3  Square Wave\n"
    + "2\ufe0f\u20e3  Sawtooth Wave\n"
    + "3\ufe0f\u20e3  Triangle Wave\n"
    + "4\ufe0f\u20e3  Exit\n"
)
EXIT = "\n\U0001f44b Exiting... Keep exploring math!\n\n"
INVALID_CHOICE = "\u274c Invalid choice. Please pick 1, 2, 3, or 4.\n\n"
WARN_LOW = "\u26a0\ufe0f Enter a value greater than or equal to 1.\n"
WARN_HIGH = "\u26a0\ufe0f For performance, keep harmonics up to 50.\n"
WARN_NUMBER = "\u26a0\ufe0f Invalid number. Try again.\n"
OPENING = "\n\U0001f5a5\ufe0f  Opening animation window... Close it to return to menu.\n"
CHOICE_PROMPT = "\U0001f3af Enter choice (1-4): "
HARMONICS_PROMPT = "\U0001f4dd Enter number of harmonics (N) (1-50): "


def simulating(waveform, n):
    return f"\n\u23f3 Simulating {waveform} wave with {n} harmonics...\n"


# Smallest valid input: square wave, N = 1, then exit.
SMALLEST_INPUTS = ["1", "1", "4"]
SMALLEST_STDOUT = WELCOME + MENU + simulating("square", 1) + OPENING + MENU + EXIT
SMALLEST_PROMPTS = [CHOICE_PROMPT, HARMONICS_PROMPT, CHOICE_PROMPT]

# Ordinary input: an invalid menu choice, then square wave with three invalid N answers (0, 51, abc) before N = 3, then exit.
ORDINARY_INPUTS = ["9", "1", "0", "51", "abc", "3", "4"]
ORDINARY_STDOUT = (
    WELCOME + MENU + INVALID_CHOICE + MENU + WARN_LOW + WARN_HIGH + WARN_NUMBER
    + simulating("square", 3) + OPENING + MENU + EXIT
)
ORDINARY_PROMPTS = [CHOICE_PROMPT, CHOICE_PROMPT] + [HARMONICS_PROMPT] * 4 + [CHOICE_PROMPT]

# Independently calculated values at the second frame (time 0.03): tips of the circles after each harmonic.
SQUARE_RADII = [1.2732395447351628, 0.4244131815783876, 0.25464790894703254]
SQUARE_TIPS_T003 = [
    (1.2726666299105776, 0.038191457021929054),
    (1.6953620980298885, 0.07633709804270655),
    (1.9471505854536049, 0.11439120599405823),
]
SAWTOOTH_RADII = [0.6366197723675814, -0.3183098861837907]
SAWTOOTH_TIPS_T003 = [(0.6363333149552888, 0.019095728510964527), (0.3185962146999155, 8.592433368429658e-06)]
TRIANGLE_RADII = [0.8105694691387022, -0.09006327434874468]
TRIANGLE_TIPS_T003 = [(0.8102047402334887, 0.024313436675686743), (0.7205059760018473, 0.01621868024119913)]

# N = 1 square wave: y after 300 and 301 calls of update() (time = 0.03 per call, first call at time 0).
Y_AFTER_300_CALLS_NEWEST = 0.5592868359746253  # time 8.97
Y_AFTER_301_CALLS_NEWEST = 0.524725552526159  # time 9.0
Y_AT_TIME_003 = 0.038191457021929054


class FakeArray(list):
    """Just enough of a numpy array for the arithmetic in main()."""

    def __rmul__(self, factor):
        return FakeArray(factor * value for value in self)

    def __radd__(self, term):
        return FakeArray(term + value for value in self)


class FakeLine:
    def __init__(self):
        self.xdata, self.ydata, self.calls = [], [], 0

    def set_data(self, xdata, ydata):
        self.xdata, self.ydata = list(xdata), list(ydata)
        self.calls += 1


class FakeAxes:
    def __init__(self):
        self.lines, self.title = [], None

    def plot(self, *_args, **_kwargs):
        line = FakeLine()
        self.lines.append(line)
        return (line,)

    def set_title(self, title):
        self.title = title

    def set_xlim(self, *_args):
        pass

    def set_ylim(self, *_args):
        pass

    def set_aspect(self, *_args, **_kwargs):
        pass

    def grid(self, *_args, **_kwargs):
        pass


class Session:
    """Everything main() did to the fakes during one run."""

    def __init__(self):
        self.stdout = ""
        self.prompts = []
        self.sleeps = []
        self.axes = []
        self.animations = []
        self.show_calls = 0
        self.result = "not run"

    @property
    def update(self):
        return self.animations[-1]["update"]

    @property
    def lines(self):
        return self.axes[-1].lines


def make_fakes(session):
    numpy = types.ModuleType("numpy")
    numpy.pi = math.pi
    numpy.cos = lambda values: FakeArray(math.cos(v) for v in values)
    numpy.sin = lambda values: FakeArray(math.sin(v) for v in values)

    def linspace(start, stop, num):
        if num == 0:
            return FakeArray()
        if num == 1:
            return FakeArray([float(start)])
        step = (stop - start) / (num - 1)
        return FakeArray(start + i * step for i in range(num))

    numpy.linspace = linspace

    def subplots(figsize=None):
        axes = FakeAxes()
        session.axes.append(axes)
        return object(), axes

    def show():
        session.show_calls += 1

    pyplot = types.ModuleType("matplotlib.pyplot")
    pyplot.subplots, pyplot.show = subplots, show

    def func_animation(fig, update, **kwargs):
        session.animations.append({"fig": fig, "update": update, **kwargs})
        return object()

    animation = types.ModuleType("matplotlib.animation")
    animation.FuncAnimation = func_animation
    matplotlib = types.ModuleType("matplotlib")
    matplotlib.pyplot, matplotlib.animation = pyplot, animation
    return {"numpy": numpy, "matplotlib": matplotlib, "matplotlib.pyplot": pyplot, "matplotlib.animation": animation}


def run_session(inputs, source_path=None):
    """Load the module under fake numpy/matplotlib and run main() with scripted input()."""
    session = Session()
    remaining = iter(inputs)

    def fake_input(prompt=""):
        session.prompts.append(prompt)
        try:
            return next(remaining)
        except StopIteration:
            raise AssertionError("unexpected extra input() call") from None

    out = io.StringIO()
    with patch.dict(sys.modules, make_fakes(session)):
        spec = importlib.util.spec_from_file_location("fourier_series_visualizer_under_test", source_path or SOURCE_PATH)
        module = importlib.util.module_from_spec(spec)
        with patch("builtins.input", side_effect=AssertionError("input() called at import")), redirect_stdout(out):
            spec.loader.exec_module(module)
        assert out.getvalue() == "", "importing printed something"
        with patch("builtins.input", fake_input), patch.object(module.time, "sleep", side_effect=session.sleeps.append), redirect_stdout(out):
            session.result = module.main()
    session.stdout = out.getvalue()
    return session


class FourierCase(unittest.TestCase):
    def assertPoint(self, line, x, y):
        self.assertEqual(len(line.xdata), 1)
        self.assertAlmostEqual(line.xdata[0], x, places=9)
        self.assertAlmostEqual(line.ydata[0], y, places=9)


class TestSourcePreconditions(unittest.TestCase):
    def test_each_precondition_is_on_the_named_source_line(self):
        with open(REAL_SOURCE_PATH, encoding="utf-8") as handle:
            lines = handle.read().splitlines()
        for number, expected in SOURCE_LINES.items():
            with self.subTest(line=number):
                self.assertIn(expected, lines[number - 1])


class TestSmallestValidInput(FourierCase):
    """Square wave, N = 1 (the smallest N that line 46 accepts)."""

    def test_n_equals_1_is_accepted(self):
        session = run_session(SMALLEST_INPUTS)
        self.assertEqual(session.stdout, SMALLEST_STDOUT)
        self.assertEqual(session.prompts, SMALLEST_PROMPTS)
        self.assertEqual(session.sleeps, [0.6])
        self.assertIsNone(session.result)

    def test_figure_and_animation_setup(self):
        session = run_session(SMALLEST_INPUTS)
        self.assertEqual(len(session.axes), 1)
        self.assertEqual(session.axes[0].title, "Fourier Series Approximation: Square Wave (N=1)")
        self.assertEqual(len(session.lines), 3 + 2 * 1)  # wave, connector, point, then one circle and one radius line
        self.assertEqual(len(session.animations), 1)
        self.assertEqual((session.animations[0]["frames"], session.animations[0]["interval"], session.animations[0]["blit"]), (400, 20, True))
        self.assertEqual(session.show_calls, 1)

    def test_first_two_frames(self):
        session = run_session(SMALLEST_INPUTS)
        wave, connector, point, circle, radius = session.lines

        session.update(0)  # time 0: the point is at (4/pi, 0)
        self.assertPoint(point, SQUARE_RADII[0], 0.0)
        self.assertEqual(wave.ydata, [0.0])
        self.assertEqual(wave.xdata, [3.0])

        session.update(1)  # time 0.03
        self.assertPoint(point, SQUARE_TIPS_T003[0][0], SQUARE_TIPS_T003[0][1])
        self.assertAlmostEqual(wave.ydata[0], Y_AT_TIME_003, places=9)
        self.assertEqual(len(wave.ydata), 2)
        self.assertAlmostEqual(wave.xdata[1], 3.06, places=9)
        self.assertAlmostEqual(connector.xdata[0], SQUARE_TIPS_T003[0][0], places=9)
        self.assertEqual(connector.xdata[1], 3)
        self.assertAlmostEqual(connector.ydata[1], Y_AT_TIME_003, places=9)
        self.assertEqual(len(circle.xdata), 50)
        self.assertAlmostEqual(circle.xdata[0], SQUARE_RADII[0], places=9)  # circle centred at the origin
        self.assertEqual(radius.xdata[0], 0)
        self.assertAlmostEqual(radius.xdata[1], SQUARE_TIPS_T003[0][0], places=9)


class TestOrdinaryInput(FourierCase):
    """Invalid answers first, then square wave with N = 3."""

    def test_output_prompts_and_sleep(self):
        session = run_session(ORDINARY_INPUTS)
        self.assertEqual(session.stdout, ORDINARY_STDOUT)
        self.assertEqual(session.prompts, ORDINARY_PROMPTS)
        self.assertEqual(session.sleeps, [0.6])
        self.assertEqual(session.show_calls, 1)

    def test_frame_values_match_independent_calculation(self):
        session = run_session(ORDINARY_INPUTS)
        session.update(0)
        session.update(1)  # time 0.03
        tip_x, tip_y = SQUARE_TIPS_T003[-1]
        point = session.lines[2]
        self.assertPoint(point, tip_x, tip_y)
        self.assertAlmostEqual(session.lines[0].ydata[0], tip_y, places=9)

    def test_radius_lines_chain_from_one_tip_to_the_next(self):
        session = run_session(ORDINARY_INPUTS)
        session.update(0)
        session.update(1)
        previous = (0, 0)
        for i, (tip_x, tip_y) in enumerate(SQUARE_TIPS_T003):
            radius_line = session.lines[3 + 2 * i + 1]
            self.assertAlmostEqual(radius_line.xdata[0], previous[0], places=9)
            self.assertAlmostEqual(radius_line.ydata[0], previous[1], places=9)
            self.assertAlmostEqual(radius_line.xdata[1], tip_x, places=9)
            self.assertAlmostEqual(radius_line.ydata[1], tip_y, places=9)
            previous = (tip_x, tip_y)

    def test_circles_are_centred_on_the_previous_tip_with_the_harmonic_radius(self):
        session = run_session(ORDINARY_INPUTS)
        session.update(0)
        session.update(1)
        centres = [(0, 0)] + SQUARE_TIPS_T003[:-1]
        for i, (centre, radius) in enumerate(zip(centres, SQUARE_RADII)):
            circle = session.lines[3 + 2 * i]
            self.assertEqual(len(circle.xdata), 50)
            self.assertAlmostEqual(circle.xdata[0], centre[0] + radius, places=9)  # angle 0
            self.assertAlmostEqual(circle.ydata[0], centre[1], places=9)

    def test_returned_artists_are_ordered_wave_connector_point_circles_then_radius_lines(self):
        session = run_session(ORDINARY_INPUTS)
        lines = session.lines
        returned = session.update(0)
        expected = [lines[0], lines[1], lines[2], lines[3], lines[5], lines[7], lines[4], lines[6], lines[8]]
        self.assertEqual(len(returned), 9)
        for position, (got, want) in enumerate(zip(returned, expected)):
            with self.subTest(position=position):
                self.assertIs(got, want)


class TestMinimalDistinguishingInput(FourierCase):
    """The smallest input that tells `y +=` from `y =` at line 111: N = 2, second frame (N = 1 cannot)."""

    def test_square_n2_second_frame_y_is_the_sum_of_both_harmonics(self):
        session = run_session(["1", "2", "4"])
        session.update(0)
        session.update(1)  # time 0.03
        tip_x, tip_y = SQUARE_TIPS_T003[1]
        self.assertPoint(session.lines[2], tip_x, tip_y)  # y = 4/pi*sin(0.03) + 4/(3*pi)*sin(0.09) = 0.0763...
        self.assertGreater(session.lines[2].ydata[0], 0.07)  # a lone second harmonic would give only 0.0381


class TestOtherWaveforms(FourierCase):
    def test_sawtooth_n2_second_frame(self):
        session = run_session(["2", "2", "4"])
        self.assertIn("sawtooth wave with 2 harmonics", session.stdout)
        session.update(0)
        session.update(1)
        self.assertPoint(session.lines[2], *SAWTOOTH_TIPS_T003[-1])
        self.assertAlmostEqual(session.lines[3].xdata[0], SAWTOOTH_RADII[0], places=9)

    def test_triangle_n2_second_frame(self):
        session = run_session(["3", "2", "4"])
        self.assertIn("triangle wave with 2 harmonics", session.stdout)
        session.update(0)
        session.update(1)
        self.assertPoint(session.lines[2], *TRIANGLE_TIPS_T003[-1])
        self.assertAlmostEqual(session.lines[3].xdata[0], abs(TRIANGLE_RADII[0]), places=9)


class TestWaveBuffer(FourierCase):
    """The wave keeps the newest 300 points, newest first (lines 121-123)."""

    def run_calls(self, calls):
        session = run_session(SMALLEST_INPUTS)
        for frame in range(calls):
            session.update(frame)
        return session.lines[0]

    def test_wave_keeps_exactly_300_points(self):
        wave = self.run_calls(300)
        self.assertEqual(len(wave.ydata), 300)
        self.assertAlmostEqual(wave.xdata[-1], 3 + 300 * 0.03, places=9)
        self.assertAlmostEqual(wave.ydata[0], Y_AFTER_300_CALLS_NEWEST, places=9)  # newest first
        self.assertEqual(wave.ydata[-1], 0.0)  # the call at time 0 is still there

    def test_the_301st_point_drops_the_oldest(self):
        wave = self.run_calls(301)
        self.assertEqual(len(wave.ydata), 300)
        self.assertAlmostEqual(wave.ydata[0], Y_AFTER_301_CALLS_NEWEST, places=9)
        self.assertAlmostEqual(wave.ydata[-1], Y_AT_TIME_003, places=9)  # the time-0 point was dropped

    def test_the_buffer_does_not_grow_past_300(self):
        self.assertEqual(len(self.run_calls(400).ydata), 300)


class TestControlledState(FourierCase):
    def test_fresh_equivalent_inputs_give_identical_results(self):
        results = []
        for _ in range(2):
            session = run_session(list(ORDINARY_INPUTS))
            session.update(0)
            session.update(1)
            results.append((session.stdout, session.prompts, session.sleeps, session.lines[2].xdata, session.lines[2].ydata))
        self.assertEqual(results[0], results[1])

    def test_exiting_straight_away_creates_no_figure(self):
        session = run_session(["4"])
        self.assertEqual(session.stdout, WELCOME + MENU + EXIT)
        self.assertEqual((len(session.axes), session.show_calls, session.sleeps), (0, 0, []))

    def test_wrong_expected_value_would_fail(self):
        self.assertNotEqual(run_session(SMALLEST_INPUTS).stdout, SMALLEST_STDOUT.replace("1 harmonics", "2 harmonics"))


if __name__ == "__main__":
    unittest.main()
