from __future__ import annotations

from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel


class MetricPoint(BaseModel):
    week: date
    value: Optional[float]
    conf_lo: Optional[float]
    conf_hi: Optional[float]
    quality_score: Optional[float]
    last_observed_at: Optional[datetime]


class HubMetadata(BaseModel):
    hub_id: str
    name: str
    country: Optional[str]
    region: Optional[str]
    hub_type: Optional[str]
    capacity_bbl: Optional[float]


class HubLatest(HubMetadata):
    week: Optional[date]
    storage_idx: Optional[float]
    exports_idx: Optional[float]
    congestion_idx: Optional[float]
    floating_idx: Optional[float]
    tightness_idx: Optional[float]
    conf_lo: Optional[float]
    conf_hi: Optional[float]
    quality_score: Optional[float]
    last_observed_at: Optional[datetime]


class HubDetail(BaseModel):
    hub: HubMetadata
    latest: Optional[HubLatest]


class MetricsResponse(BaseModel):
    hub_id: str
    metric: str
    points: list[MetricPoint]


class OverviewItem(BaseModel):
    hub_id: str
    name: str
    region: Optional[str]
    tightness_idx: Optional[float]
    storage_idx: Optional[float]
    exports_idx: Optional[float]
    congestion_idx: Optional[float]
    floating_idx: Optional[float]
    quality_score: Optional[float]
    week: Optional[date]


class OverviewResponse(BaseModel):
    last_observed_at: Optional[datetime]
    hubs: list[OverviewItem]


class ValidationScore(BaseModel):
    metric_name: str
    corr: Optional[float]
    dir_acc: Optional[float]
    mae: Optional[float]
    coverage: Optional[float]
    best_lag: Optional[int]


class ValidationResponse(BaseModel):
    scope: str
    scope_id: str
    model_version: str
    created_at: datetime
    scores: list[ValidationScore]
