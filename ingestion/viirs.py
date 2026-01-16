from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path

from ingestion.common import HubDefinition


@dataclass
class Observation:
    hub_id: str
    month: date
    source: str
    asset_uri: str | None
    quality: float | None


def fetch_monthly_composite(
    hub: HubDefinition,
    month_start: date,
    cache_dir: str | Path,
) -> Observation:
    cache_path = Path(cache_dir) / f"viirs_{hub.hub_id}_{month_start}.tif"
    return Observation(
        hub_id=hub.hub_id,
        month=month_start,
        source="viirs",
        asset_uri=str(cache_path),
        quality=0.6,
    )
