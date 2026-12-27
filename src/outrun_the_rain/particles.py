"""Windless rain in the cyclist frame. Positions in metres, time in seconds."""

from dataclasses import dataclass
from math import isfinite, pi

import numpy as np
from numpy.typing import NDArray

from .units import km_h_to_m_s, mm_h_to_m_s

Array = NDArray[np.float64]


@dataclass(frozen=True)
class Config:
    width_m: float = 10
    height_m: float = 5
    depth_m: float = 1
    speed_m_s: float = km_h_to_m_s(20)
    rainfall_m_s: float = mm_h_to_m_s(20)
    diameter_m: float = 0.002
    drop_speed_m_s: float = 6
    horizontal_area_m2: float = 0.25
    frontal_area_m2: float = 0.50
    timestep_s: float = 1 / 60

    def __post_init__(self) -> None:
        for name, value in vars(self).items():
            allow_zero = name in ("speed_m_s", "rainfall_m_s")
            if not isfinite(value) or value < 0 or (value == 0 and not allow_zero):
                raise ValueError(f"Invalid {name}")
        if self.left <= 0 or self.top >= self.height_m:
            raise ValueError("Leave clearance at the sides and above the cyclist")

    @property
    def tolerance_m(self) -> float:
        return 16 * np.finfo(float).eps * max(self.width_m, self.height_m)

    @property
    def left(self) -> float:
        return (self.width_m - self.horizontal_area_m2 / self.depth_m) / 2

    @property
    def right(self) -> float:
        return self.width_m - self.left

    @property
    def top(self) -> float:
        return self.frontal_area_m2 / self.depth_m

    @property
    def drop_m3(self) -> float:
        return 4 / 3 * pi * (self.diameter_m / 2) ** 3

    @property
    def density_m3(self) -> float:
        """Drops per cubic metre of air."""
        return self.rainfall_m_s / self.drop_speed_m_s / self.drop_m3

    @property
    def top_rate(self) -> float:
        return self.density_m3 * self.drop_speed_m_s * self.width_m * self.depth_m

    @property
    def right_rate(self) -> float:
        return self.density_m3 * self.speed_m_s * self.height_m * self.depth_m


@dataclass
class Inlet:
    rate: float
    generated: int = 0
    remainder: float = 0.0

    def emit(self, dt: float) -> int:
        expected = self.remainder + self.rate * dt
        count = int(expected)
        self.remainder = expected - count
        self.generated += count
        return count


def impacts(c: Config, x: Array, y: Array, dt: Array) -> Array:
    """Return top shares (0, 0.5 or 1), or -1 for a miss, per segment."""
    v, vr = c.speed_m_s, c.drop_speed_m_s
    # Allow a few ulps of coordinate roundoff at shared edges.
    eps = c.tolerance_m
    t = (y - c.top) / vr
    at_x = x - v * t
    top = (t >= 0) & (t <= dt + eps / vr) & (at_x >= c.left - eps) & (at_x <= c.right + eps)
    share = np.where(top, 1.0, -1.0)
    if v:
        f = (x - c.right) / v
        at_y = y - vr * f
        front = (f >= 0) & (f <= dt + eps / v) & (at_y >= -eps) & (at_y <= c.top + eps)
        share[front & (~top | (f < t))] = 0
        corner = (np.abs(at_x - c.right) <= eps) & (np.abs(at_y - c.top) <= eps)
        share[(top | front) & corner] = 0.5
    return share


class Simulation:
    """Active x and y arrays are replaced at each step."""

    def __init__(self, config: Config = Config(), seed: int | None = 42) -> None:
        self.config = c = config
        self.rng = np.random.default_rng(seed)
        self.upper = Inlet(c.top_rate)
        self.right = Inlet(c.right_rate)
        count = round(c.density_m3 * c.width_m * c.height_m * c.depth_m)
        x = self.rng.random(count) * c.width_m
        y = self.rng.random(count) * c.height_m
        # Trace backwards to roof height. Exclude the solid and its shadow.
        upstream_x = x + (c.top - y) * c.speed_m_s / c.drop_speed_m_s
        blocked = (y <= c.top) & (x <= c.right) & (upstream_x >= c.left)
        self.x, self.y = x[~blocked], y[~blocked]
        self.initial = self.active
        self.escaped = self.intercepted = self.steps = self.active_sum = 0
        self._top_drops = self.time_s = 0.0

    @property
    def active(self) -> int:
        return self.x.size

    @property
    def distance_m(self) -> float:
        return self.config.speed_m_s * self.time_s

    @property
    def top_m3(self) -> float:
        return self._top_drops * self.config.drop_m3

    @property
    def front_m3(self) -> float:
        return (self.intercepted - self._top_drops) * self.config.drop_m3

    @property
    def total_m3(self) -> float:
        return self.intercepted * self.config.drop_m3

    def step(self, dt: float | None = None) -> None:
        """Advance by dt seconds, including arrivals within this interval."""
        c = self.config
        if dt is None:
            dt = c.timestep_s
        if not isfinite(dt) or dt <= 0:
            raise ValueError("Expected a finite positive step")
        a, b = self.upper.emit(dt), self.right.emit(dt)
        x = np.concatenate((
            self.x, self.rng.random(a) * c.width_m, np.full(b, c.width_m, float)
        ))
        y = np.concatenate((
            self.y, np.full(a, c.height_m, float), self.rng.random(b) * c.height_m
        ))
        duration = np.full(x.size, dt, float)
        duration[self.active:] -= dt * self.rng.random(a + b)
        end_x = x - c.speed_m_s * duration
        end_y = y - c.drop_speed_m_s * duration

        # Only segments whose bounding boxes overlap can hit.
        eps = c.tolerance_m
        candidates = (x >= c.left - eps) & (end_x <= c.right + eps) & (end_y <= c.top + eps)
        shares = impacts(c, x[candidates], y[candidates], duration[candidates])
        hit = shares >= 0
        self._top_drops += float(shares[hit].sum())
        self.intercepted += int(hit.sum())
        collided = np.zeros(x.size, dtype=bool)
        collided[candidates] = hit
        outside = (end_x <= 0) | (end_y <= 0)
        self.escaped += int(np.count_nonzero(outside & ~collided))
        keep = ~(outside | collided)
        self.x, self.y = end_x[keep], end_y[keep]
        self.time_s += dt
        self.steps += 1
        self.active_sum += self.active

    def run_until(self, distance_m: float) -> None:
        """Advance to an absolute distance in metres."""
        v = self.config.speed_m_s
        if not isfinite(distance_m) or distance_m < 0 or not v:
            raise ValueError("Expected a reachable distance and positive speed")
        target = distance_m / v
        if distance_m == self.distance_m or target == self.time_s:
            return
        if target < self.time_s:
            raise ValueError("Cannot run backwards")
        dt = self.config.timestep_s
        remaining = target - self.time_s
        full = int(remaining / dt)
        for _ in range(full):
            self.step()
        tail = remaining - full * dt
        if tail > 0:
            self.step(tail)
        self.time_s = target
