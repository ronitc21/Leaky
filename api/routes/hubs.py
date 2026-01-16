from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session

from api.db import get_db
from api.schemas import HubDetail, HubLatest, HubMetadata


router = APIRouter(prefix="/v1/hubs", tags=["hubs"])


@router.get("", response_model=list[HubLatest])
def list_hubs(db: Session = Depends(get_db)):
    query = text(
        """
        SELECT h.hub_id, h.name, h.country, h.region, h.hub_type, h.capacity_bbl,
               m.week, m.storage_idx, m.exports_idx, m.congestion_idx, m.floating_idx,
               m.tightness_idx, m.conf_lo, m.conf_hi, m.quality_score, m.last_observed_at
        FROM hubs h
        LEFT JOIN LATERAL (
            SELECT *
            FROM metrics_weekly m
            WHERE m.hub_id = h.hub_id
            ORDER BY week DESC
            LIMIT 1
        ) m ON true
        ORDER BY h.hub_id
        """
    )
    rows = db.execute(query).mappings().all()
    return [HubLatest(**row) for row in rows]


@router.get("/{hub_id}", response_model=HubDetail)
def get_hub(hub_id: str, db: Session = Depends(get_db)):
    hub_query = text(
        """
        SELECT hub_id, name, country, region, hub_type, capacity_bbl
        FROM hubs
        WHERE hub_id = :hub_id
        """
    )
    hub_row = db.execute(hub_query, {"hub_id": hub_id}).mappings().first()
    if not hub_row:
        raise HTTPException(status_code=404, detail="Hub not found")

    metric_query = text(
        """
        SELECT h.hub_id, h.name, h.country, h.region, h.hub_type, h.capacity_bbl,
               m.week, m.storage_idx, m.exports_idx, m.congestion_idx, m.floating_idx,
               m.tightness_idx, m.conf_lo, m.conf_hi, m.quality_score, m.last_observed_at
        FROM hubs h
        LEFT JOIN LATERAL (
            SELECT *
            FROM metrics_weekly m
            WHERE m.hub_id = h.hub_id
            ORDER BY week DESC
            LIMIT 1
        ) m ON true
        WHERE h.hub_id = :hub_id
        """
    )
    metric_row = db.execute(metric_query, {"hub_id": hub_id}).mappings().first()
    latest = HubLatest(**metric_row) if metric_row else None
    return HubDetail(hub=HubMetadata(**hub_row), latest=latest)
