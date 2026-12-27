"""Vertical rain on a moving cuboid. All quantities use SI units."""

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Interception:
    duration_s: float
    top_m3: float
    front_m3: float

    @property
    def total_m3(self) -> float:
        return self.top_m3 + self.front_m3


def calculate(
    *,
    distance_m: float,
    speed_m_s: float,
    rainfall_m_s: float,
    drop_speed_m_s: float,
    horizontal_area_m2: float,
    frontal_area_m2: float,
) -> Interception:
    """Return travel time and intercepted volumes for uniform, windless rain."""
    for name, value in (
        ("distance_m", distance_m),
        ("rainfall_m_s", rainfall_m_s),
        ("horizontal_area_m2", horizontal_area_m2),
        ("frontal_area_m2", frontal_area_m2),
    ):
        if not isfinite(value) or value < 0:
            raise ValueError(f"{name} must be finite and non-negative")
    for name, value in (("speed_m_s", speed_m_s), ("drop_speed_m_s", drop_speed_m_s)):
        if not isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be finite and positive")

    duration_s = distance_m / speed_m_s
    water_fraction = rainfall_m_s / drop_speed_m_s
    return Interception(
        duration_s=duration_s,
        top_m3=rainfall_m_s * horizontal_area_m2 * duration_s,
        front_m3=water_fraction * frontal_area_m2 * distance_m,
    )
