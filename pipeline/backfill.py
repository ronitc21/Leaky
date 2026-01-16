from __future__ import annotations

from datetime import date

from pipeline.flows import run_weekly_pipeline


def backfill(hub_id: str, start: date, end: date):
    run_weekly_pipeline(hub_id=hub_id, start=start, end=end)


if __name__ == "__main__":
    backfill(hub_id="cushing", start=date(2024, 1, 1), end=date(2024, 3, 25))
