"""Compare a seeded particle run with the independent V0 reference."""

from argparse import ArgumentParser
from time import perf_counter

from .analytical import calculate
from .particles import Simulation
from .units import m3_to_litres


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--distance", type=float, default=5000, help="metres")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    start = perf_counter()
    sim = Simulation(seed=args.seed)
    sim.run_until(args.distance)
    elapsed = perf_counter() - start
    c = sim.config
    ref = calculate(
        distance_m=args.distance, speed_m_s=c.speed_m_s, rainfall_m_s=c.rainfall_m_s,
        drop_speed_m_s=c.drop_speed_m_s, horizontal_area_m2=c.horizontal_area_m2,
        frontal_area_m2=c.frontal_area_m2,
    )
    print(f"{sim.distance_m:g} m, {sim.time_s:g} s, {sim.steps} steps, seed {args.seed}")
    print(f"{elapsed:.4f} s wall, {sim.steps / elapsed:.1f} steps/s, "
          f"{sim.time_s / elapsed:.2f} simulated s/s, "
          f"{sim.active_sum / max(sim.steps, 1):.2f} mean active")
    print(f"{sim.initial=}, top={sim.upper.generated}, right={sim.right.generated}, "
          f"{sim.active=}, {sim.intercepted=}, {sim.escaped=}")
    for face in ("top", "front", "total"):
        measured = m3_to_litres(getattr(sim, face + "_m3"))
        expected = m3_to_litres(getattr(ref, face + "_m3"))
        error = f"{measured / expected - 1:+.5%}" if expected else "n/a"
        print(f"{face}: {measured:.8f} L, V0 {expected:.8f} L, error {error}")


if __name__ == "__main__":
    main()
