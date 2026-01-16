from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
import json
import yaml

from shapely.geometry import shape


@dataclass
class HubDefinition:
    hub_id: str
    name: str
    country: str
    region: str
    hub_type: str
    capacity_bbl: float | None
    roi_geom: object | None
    anchorage_geom: object | None


def _normalize_week(dt: date) -> date:
    week_start = dt - timedelta(days=dt.weekday())
    return week_start


def load_hubs(geojson_path: str | Path) -> dict[str, HubDefinition]:
    path = Path(geojson_path)
    payload = json.loads(path.read_text())
    hubs: dict[str, HubDefinition] = {}

    for feature in payload.get("features", []):
        props = feature.get("properties", {})
        hub_id = props.get("hub_id")
        if not hub_id:
            continue
        existing = hubs.get(hub_id)
        geom = shape(feature.get("geometry")) if feature.get("geometry") else None
        feature_type = props.get("feature_type")

        if not existing:
            existing = HubDefinition(
                hub_id=hub_id,
                name=props.get("name", hub_id),
                country=props.get("country", ""),
                region=props.get("region", ""),
                hub_type=props.get("hub_type", "unknown"),
                capacity_bbl=props.get("capacity_bbl"),
                roi_geom=None,
                anchorage_geom=None,
            )
            hubs[hub_id] = existing

        if feature_type == "roi":
            existing.roi_geom = geom
        elif feature_type == "anchorage":
            existing.anchorage_geom = geom

    return hubs


def load_regions(regions_path: str | Path) -> dict:
    path = Path(regions_path)
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text()) or {}


def week_bounds(week_start: date) -> tuple[date, date]:
    return week_start, week_start + timedelta(days=7)


def week_start_from_datetime(ts: datetime) -> date:
    return _normalize_week(ts.date())
