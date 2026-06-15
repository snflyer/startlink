from __future__ import annotations

import os
from dataclasses import dataclass

CELESTRAK_STARLINK_TLE_URL = "https://celestrak.org/NORAD/elements/gp.php?GROUP=starlink&FORMAT=tle"

EARTH_RADIUS_KM = 6371.0
EARTH_SCENE_RADIUS = 1.45
MU_EARTH_KM3_S2 = 398600.4418
SIMULATED_SECONDS_PER_SCENE_SECOND = 18 * 60


def int_env(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be an integer, got {raw!r}") from exc


def optional_int_env(name: str) -> int | None:
    raw = os.environ.get(name)
    if raw in (None, "", "none", "None"):
        return None
    try:
        return int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be an integer or empty, got {raw!r}") from exc


@dataclass(frozen=True)
class RenderSettings:
    tle_file: str | None
    max_satellites: int | None
    orbit_line_stride: int
    orbit_samples: int
    trajectory_samples: int
    interactive_embed: bool

    @classmethod
    def from_environment(cls) -> RenderSettings:
        return cls(
            tle_file=os.environ.get("STARLINK_TLE_FILE"),
            max_satellites=optional_int_env("STARLINK_MAX_SATELLITES"),
            orbit_line_stride=int_env("STARLINK_ORBIT_LINE_STRIDE", 25),
            orbit_samples=int_env("STARLINK_ORBIT_SAMPLES", 72),
            trajectory_samples=int_env("STARLINK_TRAJECTORY_SAMPLES", 240),
            interactive_embed=os.environ.get("STARLINK_INTERACTIVE_EMBED", "").lower() in {"1", "true", "yes"},
        )
