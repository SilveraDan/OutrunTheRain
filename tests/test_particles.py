"""Independent checks for the particle engine."""

import math
import unittest

import numpy as np

from outrun_the_rain.particles import Config, Inlet, Simulation, impacts


class RainTests(unittest.TestCase):
    def test_reference_parameters(self) -> None:
        c = Config()
        self.assertEqual((c.left, c.right, c.top), (4.875, 5.125, 0.5))
        self.assertAlmostEqual(c.drop_m3 * 1e9, 4.188790205)
        self.assertAlmostEqual(c.density_m3, 221.048532, places=5)
        self.assertAlmostEqual(c.top_rate, 13262.911924, places=5)
        self.assertAlmostEqual(c.right_rate, 6140.237002, places=5)

    def test_accumulation(self) -> None:
        inlet = Inlet(2.5)
        self.assertEqual([inlet.emit(0.5) for _ in range(4)], [1, 1, 1, 2])
        self.assertEqual(inlet.generated, 5)
        self.assertEqual(inlet.remainder, 0)
        s = Simulation()
        for _ in range(60):
            s.step()
        for inlet in (s.upper, s.right):
            self.assertAlmostEqual(inlet.generated + inlet.remainder, inlet.rate)

    def test_uniform_initial_air_and_shadow(self) -> None:
        s = Simulation(seed=10)
        c = s.config
        blocked = (s.y <= c.top) & (s.x <= c.right)
        self.assertTrue(np.all(s.x[blocked] < c.left))
        self.assertTrue(np.all((c.left - s.x[blocked]) * c.drop_speed_m_s >
                               (c.top - s.y[blocked]) * c.speed_m_s))
        # Fixed seed, equal-volume cells entirely above the shadow.
        counts, _, _ = np.histogram2d(s.x, s.y, bins=(5, 5), range=((0, 10), (0, 5)))
        np.testing.assert_allclose(counts[:, 1:], 2 * c.density_m3, rtol=0.25)

    def test_invalid_inputs(self) -> None:
        for name, value in [
            ("width_m", 0.2), ("height_m", 0.5), ("depth_m", 0),
            ("drop_speed_m_s", 0), ("speed_m_s", -1), ("diameter_m", -1),
            ("rainfall_m_s", -1), ("timestep_s", math.nan),
            ("horizontal_area_m2", math.inf), ("frontal_area_m2", 0),
        ]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                Config(**{name: value})
        s = Simulation()
        for invalid in (math.inf, math.nan, -1):
            with self.assertRaises(ValueError):
                s.step(invalid)
            with self.assertRaises(ValueError):
                s.run_until(invalid)


class MovementTests(unittest.TestCase):
    def test_segments(self) -> None:
        c = Config(speed_m_s=1, drop_speed_m_s=1)
        for x, y, dt, share in [
            (5.1, 0.6, 0.1, 1),      # top at endpoint
            (5.25, 0.25, 0.125, 0),  # front at endpoint
            (5.25, 0.625, 0.2, 0.5),
            (5.25, 0.625 + 1e-10, 0.2, 1),
            (5.25, 0.625 - 1e-10, 0.2, 0),
            (4.5, 1, 2, -1),         # left of cyclist
            (5.25, 0.1, 1, -1),      # exits below front
            (5.25, 0.25, 0.1, -1),   # too short
            (5.25, 0.4, 2, 0),       # crosses entire rectangle
            (5.25, 0.75, 1, 1),      # passes above front
        ]:
            with self.subTest(x=x, y=y, dt=dt):
                result = impacts(c, np.array([x]), np.array([y]), np.array([dt]))
                self.assertEqual(result[0], share)

    def test_corner_removed_once(self) -> None:
        s = Simulation(Config(speed_m_s=1, drop_speed_m_s=1, rainfall_m_s=0))
        s.x, s.y = np.array([5.25]), np.array([0.625])
        s.step(0.125)
        s.step(1)
        self.assertEqual((s.active, s.intercepted, s.escaped), (0, 1, 0))
        self.assertEqual(s.top_m3, s.config.drop_m3 / 2)
        self.assertEqual(s.front_m3, s.top_m3)

    def test_stationary(self) -> None:
        s = Simulation(Config(speed_m_s=0))
        s.step(1)
        self.assertGreater(s.intercepted, 0)
        self.assertEqual((s.distance_m, s.front_m3, s.right.generated), (0, 0, 0))
        with self.assertRaises(ValueError):
            s.run_until(1)

    def test_arrival_times(self) -> None:
        s = Simulation(seed=9)
        s.step()
        ages = (s.config.height_m - s.y[s.y > 4.9]) / s.config.drop_speed_m_s
        self.assertEqual(ages.size, s.upper.generated)
        self.assertTrue(np.all((ages > 0) & (ages <= s.config.timestep_s)))
        self.assertGreater(np.ptp(ages), 0.01)

    def test_arrivals_can_hit_or_escape(self) -> None:
        s = Simulation(Config(speed_m_s=0))
        s.x = s.y = np.empty(0)
        s.step(2)
        self.assertGreater(s.intercepted, 0)
        self.assertGreater(s.escaped, 0)
        self.assertEqual(s.upper.generated, s.active + s.intercepted + s.escaped)

    def test_conservation_and_seed(self) -> None:
        a, b = Simulation(seed=17), Simulation(seed=17)
        for s in (a, b):
            for dt in (0.01, 0.1, 0.7, 1.5):
                s.step(dt)
                self.assertEqual(s.initial + s.upper.generated + s.right.generated,
                                 s.active + s.intercepted + s.escaped)
                self.assertAlmostEqual(s.top_m3 + s.front_m3, s.total_m3, places=15)
        np.testing.assert_array_equal(a.x, b.x)
        np.testing.assert_array_equal(a.y, b.y)
        self.assertEqual(a.top_m3, b.top_m3)

    def test_partial_step_and_dry_run(self) -> None:
        s = Simulation(Config(speed_m_s=2, timestep_s=0.3, rainfall_m_s=0))
        s.run_until(2)
        self.assertEqual((s.steps, s.time_s, s.distance_m), (4, 1, 2))
        self.assertEqual((s.initial, s.active, s.intercepted, s.escaped), (0, 0, 0, 0))
        self.assertEqual(s.total_m3, 0)
        wet = Simulation(Config(speed_m_s=2, timestep_s=0.3))
        wet.run_until(2)
        self.assertEqual(wet.upper.generated, int(wet.config.top_rate))
        self.assertEqual(wet.right.generated, int(wet.config.right_rate))

    def test_short_reference(self) -> None:
        # Fixed seed. Nine seconds of rain over 0.25 m^2 and 25 m^3
        # of swept air at 20 litres per 21600 m^3.
        s = Simulation(seed=42)
        s.run_until(50)
        self.assertEqual((s.steps, s.time_s), (540, 9))
        np.testing.assert_allclose(
            [s.top_m3, s.front_m3], [0.0125e-3, 25 * 0.020 / 21600], rtol=0.1
        )
