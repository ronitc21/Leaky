from __future__ import annotations

from datetime import date
from pathlib import Path
import csv
import os

import httpx
from sqlalchemy import text

from api.db import SessionLocal


EIA_BASE_URL = "https://api.eia.gov/v2"


def load_eia_from_csv(path: str | Path) -> list[dict]:
    csv_path = Path(path)
    if not csv_path.exists():
        return []
    rows = []
    with csv_path.open(newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            if not row.get("week"):
                continue
            rows.append(
                {
                    "series_id": row.get("series_id", "unknown"),
                    "week": row["week"],
                    "value": row.get("value"),
                    "units": row.get("units"),
                }
            )
    return rows


def fetch_eia_weekly(series_id: str, api_key: str | None = None) -> list[dict]:
    api_key = api_key or os.getenv("EIA_API_KEY")
    if not api_key:
        return []

    url = f"{EIA_BASE_URL}/seriesid/{series_id}/data"
    params = {
        "api_key": api_key,
        "frequency": "weekly",
        "data[0]": "value",
        "sort[0][column]": "period",
        "sort[0][direction]": "desc",
        "length": 5000,
    }
    response = httpx.get(url, params=params, timeout=30)
    response.raise_for_status()
    payload = response.json()
    data = payload.get("response", {}).get("data", [])
    rows = []
    for item in data:
        rows.append(
            {
                "series_id": series_id,
                "week": item.get("period"),
                "value": item.get("value"),
                "units": item.get("units"),
            }
        )
    return rows


def ingest_eia_weekly(series_id: str, rows: list[dict]):
    db = SessionLocal()
    try:
        query = text(
            """
            INSERT INTO eia_weekly (series_id, week, value, units)
            VALUES (:series_id, :week, :value, :units)
            ON CONFLICT (series_id, week) DO UPDATE
            SET value = EXCLUDED.value,
                units = EXCLUDED.units
            """
        )
        for row in rows:
            db.execute(query, row)
        db.commit()
    finally:
        db.close()


def run_ingest(series_id: str, csv_path: str | None = None):
    rows = fetch_eia_weekly(series_id)
    if not rows and csv_path:
        rows = load_eia_from_csv(csv_path)
    ingest_eia_weekly(series_id, rows)


if __name__ == "__main__":
    run_ingest(series_id="PET.WCRSTUS1.W")
