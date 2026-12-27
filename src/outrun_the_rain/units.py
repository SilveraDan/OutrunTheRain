"""Conversions between experiment and SI units."""


def km_h_to_m_s(speed: float) -> float:
    return speed / 3.6


def mm_h_to_m_s(rainfall: float) -> float:
    return rainfall / 3_600_000


def m3_to_litres(volume: float) -> float:
    return volume * 1000
