from __future__ import annotations

import math

import numpy as np
from manim import TAU

from .config import EARTH_RADIUS_KM, EARTH_SCENE_RADIUS, MU_EARTH_KM3_S2
from .tle import SatelliteTLE


def solve_kepler(mean_anomaly_rad: float, eccentricity: float, iterations: int = 7) -> float:
    eccentric_anomaly = mean_anomaly_rad
    for _ in range(iterations):
        denominator = max(1e-9, 1 - eccentricity * math.cos(eccentric_anomaly))
        eccentric_anomaly -= (
            eccentric_anomaly - eccentricity * math.sin(eccentric_anomaly) - mean_anomaly_rad
        ) / denominator
    return eccentric_anomaly


def kepler_position_eci_km(satellite: SatelliteTLE, elapsed_seconds: float) -> np.ndarray:
    inclination = math.radians(satellite.inclination_deg)
    raan = math.radians(satellite.raan_deg)
    arg_perigee = math.radians(satellite.arg_perigee_deg)
    mean_motion_rad_s = satellite.mean_motion_rev_day * TAU / 86400.0
    mean_anomaly = (math.radians(satellite.mean_anomaly_deg) + mean_motion_rad_s * elapsed_seconds) % TAU

    semi_major_axis = (MU_EARTH_KM3_S2 / mean_motion_rad_s**2) ** (1.0 / 3.0)
    eccentric_anomaly = solve_kepler(mean_anomaly, satellite.eccentricity)
    true_anomaly = math.atan2(
        math.sqrt(1 - satellite.eccentricity**2) * math.sin(eccentric_anomaly),
        math.cos(eccentric_anomaly) - satellite.eccentricity,
    )
    radius = semi_major_axis * (1 - satellite.eccentricity * math.cos(eccentric_anomaly))
    argument_of_latitude = arg_perigee + true_anomaly

    cos_raan, sin_raan = math.cos(raan), math.sin(raan)
    cos_i, sin_i = math.cos(inclination), math.sin(inclination)
    cos_u, sin_u = math.cos(argument_of_latitude), math.sin(argument_of_latitude)

    return np.array(
        [
            radius * (cos_raan * cos_u - sin_raan * sin_u * cos_i),
            radius * (sin_raan * cos_u + cos_raan * sin_u * cos_i),
            radius * (sin_u * sin_i),
        ],
        dtype=float,
    )


def position_eci_km(satellite: SatelliteTLE, elapsed_seconds: float) -> np.ndarray:
    record = satellite.sgp4_record
    if record is None:
        return kepler_position_eci_km(satellite, elapsed_seconds)

    elapsed_days = elapsed_seconds / 86400.0
    whole_days = math.floor(elapsed_days)
    fractional_day = elapsed_days - whole_days
    error, position, _velocity = record.sgp4(record.jdsatepoch + whole_days, record.jdsatepochF + fractional_day)
    if error != 0:
        return kepler_position_eci_km(satellite, elapsed_seconds)
    return np.array(position, dtype=float)


def km_to_scene(position_km: np.ndarray) -> np.ndarray:
    return position_km / EARTH_RADIUS_KM * EARTH_SCENE_RADIUS


def orbital_period_minutes(mean_motion_rev_day: float) -> float:
    return 1440.0 / mean_motion_rev_day


def shell_key(satellite: SatelliteTLE) -> tuple[int, int]:
    mean_motion_rad_s = satellite.mean_motion_rev_day * TAU / 86400.0
    semi_major_axis = (MU_EARTH_KM3_S2 / mean_motion_rad_s**2) ** (1.0 / 3.0)
    altitude_km = semi_major_axis - EARTH_RADIUS_KM
    return int(round(altitude_km / 10) * 10), int(round(satellite.inclination_deg))


def dominant_shell_lines(satellites: list[SatelliteTLE], limit: int = 7) -> list[str]:
    shell_counts: dict[tuple[int, int], int] = {}
    for satellite in satellites:
        key = shell_key(satellite)
        shell_counts[key] = shell_counts.get(key, 0) + 1

    dominant = sorted(shell_counts.items(), key=lambda item: item[1], reverse=True)[:limit]
    return [f"{altitude:>4} km / {inclination:>3}° : {count:,} objects" for (altitude, inclination), count in dominant]


def make_satellite_trajectory(satellite: SatelliteTLE, samples: int) -> list[np.ndarray]:
    period_seconds = orbital_period_minutes(satellite.mean_motion_rev_day) * 60.0
    return [km_to_scene(position_eci_km(satellite, period_seconds * step / samples)) for step in range(samples)]


def trajectory_position(trajectory: list[np.ndarray], elapsed_seconds: float, period_seconds: float) -> np.ndarray:
    phase = (elapsed_seconds % period_seconds) / period_seconds
    scaled = phase * len(trajectory)
    index = int(scaled) % len(trajectory)
    next_index = (index + 1) % len(trajectory)
    alpha = scaled - index
    return trajectory[index] * (1 - alpha) + trajectory[next_index] * alpha
