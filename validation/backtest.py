from __future__ import annotations

from datetime import datetime
from typing import Iterable

import numpy as np
import pandas as pd
from sqlalchemy import text

from api.db import SessionLocal
from ml.model_registry import current_model_version


def _zscore(series: pd.Series) -> pd.Series:
    if series.std() == 0 or series.empty:
        return series
    return (series - series.mean()) / series.std()


def _minmax(series: pd.Series) -> pd.Series:
    if series.empty:
        return series
    min_val = series.min()
    max_val = series.max()
    if max_val == min_val:
        return series
    return (series - min_val) / (max_val - min_val)


def _directional_accuracy(series_a: pd.Series, series_b: pd.Series) -> float:
    if len(series_a) < 2 or len(series_b) < 2:
        return 0.0
    delta_a = series_a.diff().dropna()
    delta_b = series_b.diff().dropna()
    aligned = pd.concat([delta_a, delta_b], axis=1).dropna()
    if aligned.empty:
        return 0.0
    return float((np.sign(aligned.iloc[:, 0]) == np.sign(aligned.iloc[:, 1])).mean())


def load_metric_series(hub_id: str, metric: str) -> pd.DataFrame:
    db = SessionLocal()
    try:
        query = text(
            f"""
            SELECT week, {metric} AS value
            FROM metrics_weekly
            WHERE hub_id = :hub_id
            ORDER BY week
            """
        )
        rows = db.execute(query, {"hub_id": hub_id}).fetchall()
    finally:
        db.close()
    return pd.DataFrame(rows, columns=["week", "value"]).dropna()


def load_eia_series(series_id: str) -> pd.DataFrame:
    db = SessionLocal()
    try:
        query = text(
            """
            SELECT week, value
            FROM eia_weekly
            WHERE series_id = :series_id
            ORDER BY week
            """
        )
        rows = db.execute(query, {"series_id": series_id}).fetchall()
    finally:
        db.close()
    return pd.DataFrame(rows, columns=["week", "value"]).dropna()


def evaluate_lags(
    metric_df: pd.DataFrame,
    eia_df: pd.DataFrame,
    lags: Iterable[int] = (0, 1, 2),
) -> dict:
    best = {"corr": -1.0, "best_lag": 0}
    best_metrics = None
    for lag in lags:
        shifted = metric_df.copy()
        shifted["week"] = shifted["week"] + pd.to_timedelta(lag * 7, unit="D")
        joined = pd.merge(shifted, eia_df, on="week", suffixes=("_metric", "_eia"))
        if joined.empty:
            continue
        metric_z = _zscore(joined["value_metric"])
        eia_z = _zscore(joined["value_eia"])
        corr = float(metric_z.corr(eia_z)) if len(joined) > 1 else 0.0
        if corr > best["corr"]:
            best = {"corr": corr, "best_lag": lag}
            best_metrics = joined
    return {"best": best, "aligned": best_metrics}


def compute_validation_scores(metric_df: pd.DataFrame, eia_df: pd.DataFrame, lag: int):
    shifted = metric_df.copy()
    shifted["week"] = shifted["week"] + pd.to_timedelta(lag * 7, unit="D")
    joined = pd.merge(shifted, eia_df, on="week", suffixes=("_metric", "_eia"))
    if joined.empty:
        return {"corr": 0.0, "dir_acc": 0.0, "mae": 0.0, "coverage": 0.0}

    metric_norm = _minmax(joined["value_metric"])
    eia_norm = _minmax(joined["value_eia"])

    corr = float(_zscore(joined["value_metric"]).corr(_zscore(joined["value_eia"])))
    dir_acc = _directional_accuracy(joined["value_metric"], joined["value_eia"])
    mae = float(np.mean(np.abs(metric_norm - eia_norm)))
    coverage = float(len(joined) / max(len(eia_df), 1))
    return {"corr": corr, "dir_acc": dir_acc, "mae": mae, "coverage": coverage}


def write_validation(run_id: int, scope: str, scope_id: str, metric: str, scores: dict, best_lag: int):
    db = SessionLocal()
    try:
        query = text(
            """
            INSERT INTO validation_results (
              run_id, scope, scope_id, metric_name, corr, dir_acc, mae, coverage, best_lag
            )
            VALUES (
              :run_id, :scope, :scope_id, :metric_name, :corr, :dir_acc, :mae, :coverage, :best_lag
            )
            ON CONFLICT (run_id, scope, scope_id, metric_name) DO UPDATE
            SET corr = EXCLUDED.corr,
                dir_acc = EXCLUDED.dir_acc,
                mae = EXCLUDED.mae,
                coverage = EXCLUDED.coverage,
                best_lag = EXCLUDED.best_lag
            """
        )
        db.execute(
            query,
            {
                "run_id": run_id,
                "scope": scope,
                "scope_id": scope_id,
                "metric_name": metric,
                "corr": scores["corr"],
                "dir_acc": scores["dir_acc"],
                "mae": scores["mae"],
                "coverage": scores["coverage"],
                "best_lag": best_lag,
            },
        )
        db.commit()
    finally:
        db.close()


def create_validation_run() -> int:
    db = SessionLocal()
    try:
        model_version = current_model_version().version
        query = text(
            """
            INSERT INTO validation_runs (model_version, created_at, notes)
            VALUES (:model_version, :created_at, :notes)
            RETURNING run_id
            """
        )
        result = db.execute(
            query,
            {"model_version": model_version, "created_at": datetime.utcnow(), "notes": "auto"},
        )
        run_id = result.scalar_one()
        db.commit()
        return run_id
    finally:
        db.close()


def run_backtest(hub_id: str, series_id: str, metric: str = "storage_idx"):
    metric_df = load_metric_series(hub_id, metric)
    eia_df = load_eia_series(series_id)
    if metric_df.empty or eia_df.empty:
        return None
    best = evaluate_lags(metric_df, eia_df)
    best_lag = best["best"]["best_lag"]
    scores = compute_validation_scores(metric_df, eia_df, best_lag)
    run_id = create_validation_run()
    write_validation(run_id, "hub", hub_id, metric, scores, best_lag)
    return {"run_id": run_id, "best_lag": best_lag, "scores": scores}


if __name__ == "__main__":
    run_backtest(hub_id="cushing", series_id="PET.WCRSTUS1.W", metric="storage_idx")
