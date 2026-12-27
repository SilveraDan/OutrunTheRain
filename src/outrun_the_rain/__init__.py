"""OutrunTheRain reference experiment."""

from .analytical import calculate
from .units import km_h_to_m_s, m3_to_litres, mm_h_to_m_s


def main() -> None:
    print("5000 m | 20 mm/h | drops 6 m/s | top 0.25 m^2 | front 0.50 m^2")
    print("Speed (km/h)  Duration (s)    Top (L)  Front (L)  Total (L)")
    for speed in (5, 10, 15, 20, 25, 30, 40, 50):
        result = calculate(
            distance_m=5000,
            speed_m_s=km_h_to_m_s(speed),
            rainfall_m_s=mm_h_to_m_s(20),
            drop_speed_m_s=6,
            horizontal_area_m2=0.25,
            frontal_area_m2=0.50,
        )
        print(
            f"{speed:12}  {result.duration_s:12.1f}  "
            f"{m3_to_litres(result.top_m3):9.6f}  "
            f"{m3_to_litres(result.front_m3):9.6f}  "
            f"{m3_to_litres(result.total_m3):9.6f}"
        )
