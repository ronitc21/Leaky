from __future__ import annotations

from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from api.db import get_db
from api.schemas import MetricsResponse, MetricPoint, OverviewItem, OverviewResponse


router = APIRouter(prefix="/v1", tags=["metrics"])

METRIC_COLUMNS = {
    "storage_idx": "storage_idx",
    "exports_idx": "exports_idx",
    "congestion_idx": "congestion_idx",
    "floating_idx": "floating_idx",
    "tightness_idx": "tightness_idx",
}


@router.get("/metrics", response_model=MetricsResponse)
def get_metrics(
    scope: str = Query("hub", pattern="^(hub|region|global)$"),
    id: str | None = None,
    metric: str = Query("tightness_idx"),
    start: date | None = None,
    end: date | None = None,
    db: Session = Depends(get_db),
):
    metric_col = METRIC_COLUMNS.get(metric)
    if not metric_col:
        raise HTTPException(status_code=400, detail="Invalid metric")

    params = {"metric_col": metric_col, "start": start, "end": end}
    date_filter = ""
    if start:
        date_filter += " AND week >= :start"
    if end:
        date_filter += " AND week <= :end"

    if scope == "hub":
        if not id:
            raise HTTPException(status_code=400, detail="hub id is required")
        params["hub_id"] = id
        query = text(
            f"""
            SELECT week,
                   {metric_col} AS value,
                   conf_lo,
                   conf_hi,
                   quality_score,
                   last_observed_at
            FROM metrics_weekly
            WHERE hub_id = :hub_id
            {date_filter}
            ORDER BY week
            """
        )
    elif scope == "region":
        if not id:
            raise HTTPException(status_code=400, detail="region id is required")
        params["region"] = id
        query = text(
            f"""
            SELECT m.week,
                   AVG(m.{metric_col}) AS value,
                   AVG(m.conf_lo) AS conf_lo,
                   AVG(m.conf_hi) AS conf_hi,
                   AVG(m.quality_score) AS quality_score,
                   MAX(m.last_observed_at) AS last_observed_at
            FROM metrics_weekly m
            JOIN hubs h ON h.hub_id = m.hub_id
            WHERE h.region = :region
            {date_filter}
            GROUP BY m.week
            ORDER BY m.week
            """
        )
    else:
        query = text(
            f"""
            SELECT week,
                   AVG({metric_col}) AS value,
                   AVG(conf_lo) AS conf_lo,
                   AVG(conf_hi) AS conf_hi,
                   AVG(quality_score) AS quality_score,
                   MAX(last_observed_at) AS last_observed_at
            FROM metrics_weekly
            WHERE 1=1
            {date_filter}
            GROUP BY week
            ORDER BY week
            """
        )

    rows = db.execute(query, params).mappings().all()
    points = [MetricPoint(**row) for row in rows]
    return MetricsResponse(hub_id=id or scope, metric=metric, points=points)


@router.get("/overview", response_model=OverviewResponse)
def get_overview(db: Session = Depends(get_db)):
    query = text(
        """
        SELECT h.hub_id,
               h.name,
               h.region,
               m.week,
               m.tightness_idx,
               m.storage_idx,
               m.exports_idx,
               m.congestion_idx,
               m.floating_idx,
               m.quality_score,
               m.last_observed_at
        FROM hubs h
        LEFT JOIN LATERAL (
            SELECT *
            FROM metrics_weekly
            WHERE hub_id = h.hub_id
            ORDER BY week DESC
            LIMIT 1
        ) m ON true
        ORDER BY h.hub_id
        """
    )
    rows = db.execute(query).mappings().all()
    hubs = [OverviewItem(**row) for row in rows]
    last_observed_at = None
    for row in rows:
        if row.get("last_observed_at"):
            if not last_observed_at or row["last_observed_at"] > last_observed_at:
                last_observed_at = row["last_observed_at"]
    return OverviewResponse(last_observed_at=last_observed_at, hubs=hubs)
