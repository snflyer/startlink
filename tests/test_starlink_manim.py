from pathlib import Path

from starlink_manim.config import RenderSettings
from starlink_manim.orbit import orbital_period_minutes, trajectory_position
from starlink_manim.tle import fetch_starlink_tles, tle_checksum_is_valid

SAMPLE_TLE = Path(__file__).resolve().parents[1] / "data" / "starlink_sample.tle"


def test_tle_checksum_accepts_sample_lines():
    lines = SAMPLE_TLE.read_text().splitlines()
    tle_lines = [line for line in lines if line.startswith(("1 ", "2 "))]

    assert tle_lines
    assert all(tle_checksum_is_valid(line) for line in tle_lines)


def test_fetch_starlink_tles_from_local_file():
    settings = RenderSettings(
        tle_file=str(SAMPLE_TLE),
        max_satellites=None,
        orbit_line_stride=1,
        orbit_samples=12,
        trajectory_samples=24,
        interactive_embed=False,
    )

    satellites = fetch_starlink_tles(settings)

    assert len(satellites) == 3
    assert satellites[0].name == "STARLINK-1008"
    assert satellites[0].inclination_deg == 53.0533


def test_orbital_period_uses_mean_motion():
    assert round(orbital_period_minutes(15.0), 2) == 96.0


def test_trajectory_position_interpolates_closed_path():
    import numpy as np

    trajectory = [np.array([0.0, 0.0, 0.0]), np.array([10.0, 0.0, 0.0])]

    assert trajectory_position(trajectory, 0.5, 2.0).tolist() == [5.0, 0.0, 0.0]
