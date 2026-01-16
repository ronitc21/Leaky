from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

from ingestion.common import HubDefinition


@dataclass
class Observation:
    hub_id: str
    week: date
    source: str
    asset_uri: str | None
    cloud_frac: float | None
    quality: float | None


def fetch_weekly_optical_composite(
    hub: HubDefinition,
    week_start: date,
    cache_dir: str | Path,
) -> Observation:
    cache_path = Path(cache_dir) / f"sentinel2_{hub.hub_id}_{week_start}.tif"
    return Observation(
        hub_id=hub.hub_id,
        week=week_start,
        source="sentinel2",
        asset_uri=str(cache_path),
        cloud_frac=0.35,
        quality=0.7,
    )


def build_weekly_observations(
    hub: HubDefinition,
    weeks: list[date],
    cache_dir: str | Path,
) -> list[Observation]:
    return [fetch_weekly_optical_composite(hub, week, cache_dir) for week in weeks]
