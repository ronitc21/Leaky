from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
from typing import Iterable

from prefect import flow, task
from sqlalchemy import text

from api.db import SessionLocal
from ingestion.ais import aggregate_weekly_metrics, load_events_from_csv
from ingestion.common import load_hubs
from ingestion.sentinel1 import build_weekly_observations as build_s1
from ingestion.sentinel2 import build_weekly_observations as build_s2
from ml.fusion.calibrate import calibrate_baselines
from ml.fusion.compute_indices import WeeklyInput, compute_indices
from ml.model_registry import current_model_version


def _week_range(start: date, end: date) -> list[date]:
    weeks = []
    cursor = start
    while cursor <= end:
        weeks.append(cursor)
        cursor += timedelta(days=7)
    return weeks


@task
def upsert_hub_metadata(hub):
    db = SessionLocal()
    try:
        query = text(
            """
            INSERT INTO hubs (hub_id, name, country, region, hub_type, capacity_bbl)
            VALUES (:hub_id, :name, :country, :region, :hub_type, :capacity_bbl)
            ON CONFLICT (hub_id) DO UPDATE
            SET name = EXCLUDED.name,
                country = EXCLUDED.country,
                region = EXCLUDED.region,
                hub_type = EXCLUDED.hub_type,
                capacity_bbl = EXCLUDED.capacity_bbl
            """
        )
        db.execute(
            query,
            {
                "hub_id": hub.hub_id,
                "name": hub.name,
                "country": hub.country,
                "region": hub.region,
                "hub_type": hub.hub_type,
                "capacity_bbl": hub.capacity_bbl,
            },
        )
        roi_wkt = hub.roi_geom.wkt if hub.roi_geom else None
        anchorage_wkt = hub.anchorage_geom.wkt if hub.anchorage_geom else None
        roi_query = text(
            """
            INSERT INTO hub_rois (hub_id, roi_geom, anchorage_geom, updated_at)
            VALUES (
              :hub_id,
              CASE WHEN :roi_wkt IS NULL THEN NULL ELSE ST_GeomFromText(:roi_wkt, 4326) END,
              CASE WHEN :anchorage_wkt IS NULL THEN NULL ELSE ST_GeomFromText(:anchorage_wkt, 4326) END,
              NOW()
            )
            ON CONFLICT (hub_id) DO UPDATE
            SET roi_geom = EXCLUDED.roi_geom,
                anchorage_geom = EXCLUDED.anchorage_geom,
                updated_at = EXCLUDED.updated_at
            """
        )
        db.execute(
            roi_query,
            {
                "hub_id": hub.hub_id,
                "roi_wkt": roi_wkt,
                "anchorage_wkt": anchorage_wkt,
            },
        )
        db.commit()
    finally:
        db.close()


@task
def write_observations(hub_id: str, observations: Iterable):
    db = SessionLocal()
    try:
        query = text(
            """
            INSERT INTO observations (hub_id, ts, source, asset_uri, cloud_frac, quality)
            VALUES (:hub_id, :ts, :source, :asset_uri, :cloud_frac, :quality)
            """
        )
        for obs in observations:
            db.execute(
                query,
                {
                    "hub_id": hub_id,
                    "ts": obs.week,
                    "source": obs.source,
                    "asset_uri": obs.asset_uri,
                    "cloud_frac": obs.cloud_frac,
                    "quality": obs.quality,
                },
            )
        db.commit()
    finally:
        db.close()


@task
def write_metrics(indices):
    db = SessionLocal()
    try:
        query = text(
            """
            INSERT INTO metrics_weekly (
              hub_id, week, storage_idx, exports_idx, congestion_idx, floating_idx,
              tightness_idx, conf_lo, conf_hi, quality_score, model_version, last_observed_at
            )
            VALUES (
              :hub_id, :week, :storage_idx, :exports_idx, :congestion_idx, :floating_idx,
              :tightness_idx, :conf_lo, :conf_hi, :quality_score, :model_version, NOW()
            )
            ON CONFLICT (hub_id, week) DO UPDATE
            SET storage_idx = EXCLUDED.storage_idx,
                exports_idx = EXCLUDED.exports_idx,
                congestion_idx = EXCLUDED.congestion_idx,
                floating_idx = EXCLUDED.floating_idx,
                tightness_idx = EXCLUDED.tightness_idx,
                conf_lo = EXCLUDED.conf_lo,
                conf_hi = EXCLUDED.conf_hi,
                quality_score = EXCLUDED.quality_score,
                model_version = EXCLUDED.model_version,
                last_observed_at = EXCLUDED.last_observed_at
            """
        )
        db.execute(
            query,
            {
                "hub_id": indices.hub_id,
                "week": indices.week,
                "storage_idx": indices.storage_idx,
                "exports_idx": indices.exports_idx,
                "congestion_idx": indices.congestion_idx,
                "floating_idx": indices.floating_idx,
                "tightness_idx": indices.tightness_idx,
                "conf_lo": indices.conf_lo,
                "conf_hi": indices.conf_hi,
                "quality_score": indices.quality_score,
                "model_version": indices.model_version,
            },
        )
        db.commit()
    finally:
        db.close()


@flow
def run_weekly_pipeline(
    hub_id: str,
    start: date,
    end: date,
    data_dir: str = "data",
    cache_dir: str = "data/cache",
):
    hubs = load_hubs(Path("config") / "hubs.geojson")
    hub = hubs.get(hub_id)
    if not hub:
        raise ValueError(f"Unknown hub: {hub_id}")

    upsert_hub_metadata(hub)
    weeks = _week_range(start, end)

    events_path = Path(data_dir) / f"ais_{hub_id}.csv"
    events = load_events_from_csv(events_path)
    weekly_ais = aggregate_weekly_metrics(hub, events)

    s1_obs = build_s1(hub, weeks, cache_dir)
    s2_obs = build_s2(hub, weeks, cache_dir)
    write_observations(hub.hub_id, s1_obs + s2_obs)

    baselines = calibrate_baselines()
    model_version = current_model_version().version
    baselines_dict = {
        "exports_bbl": baselines.baseline_exports_bbl,
        "congestion": baselines.baseline_congestion,
        "floating": baselines.baseline_floating,
    }

    s2_by_week = {obs.week: obs for obs in s2_obs}
    for week in weeks:
        ais_metrics = weekly_ais.get(
            week,
            None,
        )
        storage_change_score = 0.0
        cloud_frac = s2_by_week.get(week).cloud_frac if s2_by_week.get(week) else 0.5
        inputs = WeeklyInput(
            hub_id=hub.hub_id,
            week=week,
            capacity_est_bbl=ais_metrics.capacity_est_bbl if ais_metrics else 0.0,
            anchored_count=ais_metrics.anchored_count if ais_metrics else 0,
            median_dwell_hours=ais_metrics.median_dwell_hours if ais_metrics else 0.0,
            floating_count=ais_metrics.floating_count if ais_metrics else 0,
            storage_change_score=storage_change_score,
            cloud_frac=cloud_frac,
            sar_available=True,
            ais_coverage=1.0 if ais_metrics else 0.2,
        )
        indices = compute_indices(inputs, baselines=baselines_dict, model_version=model_version)
        write_metrics(indices)
