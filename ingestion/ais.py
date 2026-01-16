from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
import csv
from statistics import median

from ingestion.common import HubDefinition, week_start_from_datetime


VESSEL_CAPACITY_BBL = {
    "small_tanker": 300_000,
    "aframax": 750_000,
    "suezmax": 1_000_000,
    "vlcc": 2_000_000,
}


@dataclass
class AisEvent:
    timestamp: datetime
    event: str
    dwell_hours: float | None
    vessel_class: str | None


@dataclass
class WeeklyAisMetrics:
    hub_id: str
    week: date
    departures: int
    anchored_count: int
    median_dwell_hours: float
    floating_count: int
    capacity_est_bbl: float


def load_events_from_csv(path: str | Path) -> list[AisEvent]:
    csv_path = Path(path)
    if not csv_path.exists():
        return []
    events: list[AisEvent] = []
    with csv_path.open(newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            try:
                ts = datetime.fromisoformat(row["timestamp"])
            except Exception:
                continue
            events.append(
                AisEvent(
                    timestamp=ts,
                    event=row.get("event", ""),
                    dwell_hours=float(row["dwell_hours"]) if row.get("dwell_hours") else None,
                    vessel_class=row.get("vessel_class"),
                )
            )
    return events


def aggregate_weekly_metrics(
    hub: HubDefinition,
    events: list[AisEvent],
) -> dict[date, WeeklyAisMetrics]:
    buckets: dict[date, list[AisEvent]] = {}
    for event in events:
        week = week_start_from_datetime(event.timestamp)
        buckets.setdefault(week, []).append(event)

    weekly: dict[date, WeeklyAisMetrics] = {}
    for week, week_events in buckets.items():
        departures = sum(1 for e in week_events if e.event == "departure")
        anchored_events = [e for e in week_events if e.event == "anchored"]
        anchored_count = len(anchored_events)
        dwell_values = [e.dwell_hours for e in anchored_events if e.dwell_hours is not None]
        median_dwell = float(median(dwell_values)) if dwell_values else 0.0
        floating_count = sum(1 for e in week_events if e.event == "floating")
        capacity_est = 0.0
        for e in week_events:
            if e.event != "departure":
                continue
            vessel_class = e.vessel_class or "aframax"
            capacity_est += VESSEL_CAPACITY_BBL.get(vessel_class, 750_000)

        weekly[week] = WeeklyAisMetrics(
            hub_id=hub.hub_id,
            week=week,
            departures=departures,
            anchored_count=anchored_count,
            median_dwell_hours=median_dwell,
            floating_count=floating_count,
            capacity_est_bbl=capacity_est,
        )

    return weekly
