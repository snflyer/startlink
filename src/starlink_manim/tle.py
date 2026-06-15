from __future__ import annotations

import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any

try:
    from sgp4.api import Satrec
except ImportError:
    Satrec = None

from .config import CELESTRAK_STARLINK_TLE_URL, RenderSettings


@dataclass(frozen=True)
class SatelliteTLE:
    name: str
    line1: str
    line2: str
    inclination_deg: float
    raan_deg: float
    eccentricity: float
    arg_perigee_deg: float
    mean_anomaly_deg: float
    mean_motion_rev_day: float
    sgp4_record: Any = None


def tle_checksum_is_valid(line: str) -> bool:
    if len(line) < 69 or not line[68].isdigit():
        return False
    checksum = 0
    for char in line[:68]:
        if char.isdigit():
            checksum += int(char)
        elif char == "-":
            checksum += 1
    return checksum % 10 == int(line[68])


def load_tle_text(tle_file: str | None = None) -> str:
    if tle_file:
        with open(tle_file, encoding="utf-8") as file:
            return file.read()

    try:
        request = urllib.request.Request(
            CELESTRAK_STARLINK_TLE_URL,
            headers={"User-Agent": "manim-starlink-visualization/1.0"},
        )
        with urllib.request.urlopen(request, timeout=30) as response:
            if response.status != 200:
                raise RuntimeError(f"CelesTrak returned HTTP {response.status}")
            return response.read().decode("utf-8", errors="replace")
    except urllib.error.URLError as exc:
        raise RuntimeError(
            "Unable to fetch Starlink TLE data from CelesTrak. "
            "If the endpoint is unavailable or rate-limited, set STARLINK_TLE_FILE to a local Starlink TLE file. "
            f"Original error: {exc}"
        ) from exc


def parse_starlink_tles(raw: str) -> list[SatelliteTLE]:
    lines = [line.strip() for line in raw.splitlines() if line.strip()]
    satellites: list[SatelliteTLE] = []

    for index in range(0, len(lines) - 2, 3):
        name, line1, line2 = lines[index], lines[index + 1], lines[index + 2]
        if not line1.startswith("1 ") or not line2.startswith("2 "):
            continue
        if not tle_checksum_is_valid(line1) or not tle_checksum_is_valid(line2):
            continue

        parts = line2.split()
        if len(parts) < 8:
            continue

        try:
            sgp4_record = Satrec.twoline2rv(line1, line2) if Satrec is not None else None
            satellites.append(
                SatelliteTLE(
                    name=name,
                    line1=line1,
                    line2=line2,
                    inclination_deg=float(parts[2]),
                    raan_deg=float(parts[3]),
                    eccentricity=float("0." + parts[4]),
                    arg_perigee_deg=float(parts[5]),
                    mean_anomaly_deg=float(parts[6]),
                    mean_motion_rev_day=float(parts[7]),
                    sgp4_record=sgp4_record,
                )
            )
        except ValueError:
            continue

    return satellites


def fetch_starlink_tles(settings: RenderSettings | None = None) -> list[SatelliteTLE]:
    settings = settings or RenderSettings.from_environment()
    satellites = parse_starlink_tles(load_tle_text(settings.tle_file))
    if not satellites:
        raise RuntimeError("No parseable Starlink TLE records were found")
    return satellites if settings.max_satellites is None else satellites[: settings.max_satellites]


def propagation_label() -> str:
    if Satrec is None:
        return "Kepler approximation from TLE mean elements"
    return "SGP4 when available; Kepler fallback on propagation errors"
