from datetime import datetime

from ingestion.ais import AisEvent, aggregate_weekly_metrics
from ingestion.common import HubDefinition


def test_aggregate_weekly_metrics():
    hub = HubDefinition(
        hub_id="cushing",
        name="Cushing",
        country="US",
        region="us_midcontinent",
        hub_type="storage",
        capacity_bbl=1.0,
        roi_geom=None,
        anchorage_geom=None,
    )
    events = [
        AisEvent(datetime(2024, 1, 3, 12, 0), "departure", None, "aframax"),
        AisEvent(datetime(2024, 1, 4, 12, 0), "anchored", 12.0, None),
        AisEvent(datetime(2024, 1, 5, 12, 0), "floating", None, None),
    ]
    weekly = aggregate_weekly_metrics(hub, events)
    assert weekly
    week = list(weekly.keys())[0]
    metrics = weekly[week]
    assert metrics.departures == 1
    assert metrics.anchored_count == 1
    assert metrics.floating_count == 1
