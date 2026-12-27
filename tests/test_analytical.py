import math
import unittest

from outrun_the_rain.analytical import calculate
from outrun_the_rain.units import km_h_to_m_s, m3_to_litres, mm_h_to_m_s


REFERENCE = dict(
    distance_m=5000,
    speed_m_s=20 / 3.6,
    rainfall_m_s=0.020 / 3600,
    drop_speed_m_s=6,
    horizontal_area_m2=0.25,
    frontal_area_m2=0.5,
)


class AnalyticalTests(unittest.TestCase):
    def test_reference(self) -> None:
        result = calculate(**REFERENCE)
        # 1/4 hour gives 5 mm on top. The front sweeps 2500 m^3
        # containing 20 litres per 21600 m^3 of air.
        self.assertAlmostEqual(result.duration_s, 900)
        self.assertAlmostEqual(result.top_m3, 0.00125, places=12)
        self.assertAlmostEqual(result.front_m3, 2.314814815e-3, places=12)
        self.assertAlmostEqual(result.total_m3, 3.564814815e-3, places=12)

    def test_conversions(self) -> None:
        self.assertAlmostEqual(km_h_to_m_s(36), 10)
        self.assertAlmostEqual(mm_h_to_m_s(3.6), 1e-6, places=15)
        self.assertAlmostEqual(m3_to_litres(0.0025), 2.5)

    def test_zero_and_double(self) -> None:
        base = calculate(**REFERENCE)
        for key in ("rainfall_m_s", "distance_m"):
            for factor in (0, 2):
                with self.subTest(key=key, factor=factor):
                    result = calculate(**(REFERENCE | {key: factor * REFERENCE[key]}))
                    for field in ("top_m3", "front_m3", "total_m3"):
                        self.assertAlmostEqual(
                            getattr(result, field), factor * getattr(base, field), places=12
                        )

    def test_speed_effect(self) -> None:
        previous = calculate(**REFERENCE)
        for exponent in range(1, 31):
            speed = REFERENCE["speed_m_s"] * 2**exponent
            result = calculate(**(REFERENCE | {"speed_m_s": speed}))
            self.assertAlmostEqual(result.top_m3, previous.top_m3 / 2, places=14)
            self.assertAlmostEqual(result.front_m3, previous.front_m3, places=14)
            self.assertLess(result.total_m3, previous.total_m3)
            self.assertGreater(result.total_m3, result.front_m3)
            previous = result
        self.assertLess(previous.total_m3 - previous.front_m3, 2e-12)

    def test_invalid_inputs(self) -> None:
        for key in REFERENCE:
            invalid = [-1.0, math.nan, math.inf, -math.inf]
            if key in ("speed_m_s", "drop_speed_m_s"):
                invalid.append(0.0)
            for value in invalid:
                with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                    calculate(**(REFERENCE | {key: value}))
