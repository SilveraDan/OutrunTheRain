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
