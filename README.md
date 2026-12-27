# OutrunTheRain

Does cycling faster over a fixed distance reduce the volume of rain
intercepted by a cyclist? In V0, yes, provided it rains and the distance
and horizontal area are positive. This measures water crossing the exposed
surfaces, not absorption by clothing or perceived wetness.

## Run on Windows

Install uv and use Python 3.12 (pinned in .python-version). From the
repository root, uv sync prepares the environment from the lockfile.
V0 has no third-party runtime or test dependencies.

    uv sync
    uv run python main.py
    uv run python -m unittest discover -s tests -v

The installed command `uv run outrun-the-rain` runs the same experiment.

## Physics

A rigid upright cuboid travels horizontally at constant speed with one
face normal to its motion. Uniform, steady rain falls vertically at a
single terminal speed. There is no wind, aerodynamic deflection,
absorption, splashing, runoff or evaporation. Each first impact counts
once. Only the top and front receive incoming flux. Their shared edge
has zero area.

Use SI inputs in `outrun_the_rain.analytical.calculate`. Distance D (m), rainfall
depth rate R (m/s), top area Ah and frontal area Af (m^2) are non-negative.
Cyclist speed v and downward drop speed vr (m/s) are positive. All must
be finite. The demo divides km/h by 3.6 and mm/h by 3,600,000 before
calculation and multiplies cubic metres by 1,000 for litres.

In one second a horizontal square metre receives R cubic metres of
water from vr cubic metres of air. The dimensionless water volume
fraction is therefore R / vr. In the cyclist's frame the incoming
normal speeds are vr at the top and v at the front. Multiplying water
fraction by normal speed and area gives a volume rate (m^3/s).

    T       = D / v                         [s]
    V_top   = (R / vr) vr Ah T = R Ah D / v [m^3]
    V_front = (R / vr) v Af T  = R Af D / vr [m^3]
    V_total = V_top + V_front               [m^3]

The front sweeps the same air volume Af D at every speed. Doubling
speed halves the top contribution, so the total approaches V_front
with diminishing savings. This mathematical limit does not predict
real riding conditions where posture, airflow and spray can change.

## Benchmark

For 5000 m at 20 km/h, 20 mm/h of rain, vr = 6 m/s, Ah = 0.25 m^2
and Af = 0.50 m^2, the trip takes 900 s. A quarter hour deposits
5 mm on top (1.25 L). The front sweeps 2500 m^3 at 20 L per 21600 m^3
of air (2.314815 L), giving 3.564815 L total. Use this analytical
baseline to validate future numerical models under matching assumptions.

## V1.1 headless particles

NumPy supplies float64 arrays and seeded random sampling for V1.1.
V0 still uses only the standard library. Run a short check first, then
the full comparison from the repository root.

    uv run python -m outrun_the_rain.benchmark --distance 50 --seed 42
    uv run python -m outrun_the_rain.benchmark

The benchmark times initialization and physics without rendering or
delays. It samples active counts after each step and calls V0 only
after the run. To advance the engine directly, use SI values.

```python
from outrun_the_rain.particles import Config, Simulation

sim = Simulation(Config(timestep_s=1 / 60), seed=42)
sim.step()
print(sim.time_s, sim.active, sim.x, sim.y)
sim.run_until(5000)  # absolute distance, with a shorter last step if needed
print(sim.distance_m, sim.top_m3, sim.front_m3, sim.total_m3)
```

Treat x and y as read-only snapshots. Each step replaces both arrays.
Zero cycling speed supports stepping only. The default experiment uses
the V0 benchmark above with identical 2 mm spherical drops. They move
as independent points with velocity (-v, -vr) from a bottom-left origin
in a 10 by 5 m window with depth P = 1 m. The grounded rectangle spans
x = 4.875 to 5.125 m and y = 0 to 0.5 m. Its width Ah/P and height Af/P
must be positive and leave space above and on both sides. Depth converts
the 2D lengths to exposed areas. There is no lateral motion, interaction,
bounce, fragmentation or absorption.

### Sampling and transport

    Vdrop = 4 pi r^3 / 3                 [m^3]
    phi   = R / vr                        [dimensionless]
    n     = phi / Vdrop                   [drops/m^3]
    N     = round(n L H P)                [drops before exclusions]
    top inlet   = n vr L P                [drops/s]
    right inlet = n v H P                 [drops/s]

Each inlet sweeps its area times its normal speed in air per second.
Sample N independent uniform points over width L and height H. Below
roof height, discard points at or left of the front whose backward ray
reaches roof height at or right of the rear edge. This removes both the
solid and its downstream rain shadow without counting warm-up impacts.

Each inlet adds rate times step duration to its own fractional balance,
emits the integer part and carries the remainder. Counts are deterministic
apart from floating-point rounding, with no Poisson fluctuations. Entry
position along the inlet and entry time t0 in [0, dt) are uniform.
New drops travel for dt - t0. Existing drops travel for dt.

For each potentially overlapping segment, test roof time (y - ymax)/vr
and, for v > 0, front time (x - xmax)/v. Keep times within the segment
whose other coordinate lies on the face. The first valid impact removes
the drop, even if it would end outside the window. A shared corner gets
half a drop per face. The spatial tolerance is 16 times float64 machine
epsilon times the larger window dimension, converted to time by normal
speed for endpoint comparisons. Remaining drops reaching ground or the
left edge escape. Check the particle balance after any step.

    initial + upper.generated + right.generated = active + intercepted + escaped

### Reference check

At seed 42 the 900 s run (54,000 steps) counted 849,684 impacts.

| Face | V0 (L) | V1.1 (L) | Signed relative error |
| --- | ---: | ---: | ---: |
| Top | 1.25000000 | 1.25005228 | +0.00418% |
| Front | 2.31481481 | 2.30909573 | -0.24706% |
| Total | 3.56481481 | 3.55914802 | -0.15896% |

This checks mathematical agreement under shared assumptions. It provides
no empirical evidence about clothing wetness. Finite sampling, integer
counts and floating-point edge decisions limit precision. Changing the
seed or step changes the sample. Very small diameters increase memory
and work as the inverse cube of diameter.
