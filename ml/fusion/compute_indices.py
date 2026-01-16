from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Iterable

import numpy as np


@dataclass
class WeeklyInput:
    hub_id: str
    week: date
    capacity_est_bbl: float
    anchored_count: int
    median_dwell_hours: float
    floating_count: int
    storage_change_score: float
    cloud_frac: float
    sar_available: bool
    ais_coverage: float


@dataclass
class WeeklyIndices:
    hub_id: str
    week: date
    storage_idx: float
    exports_idx: float
    congestion_idx: float
    floating_idx: float
    tightness_idx: float
    conf_lo: float
    conf_hi: float
    quality_score: float
    model_version: str


def _scale(value: float, baseline: float) -> float:
    if baseline <= 0:
        return 0.0
    return float(np.clip(100.0 * value / baseline, 0.0, 100.0))


def bootstrap_ci(
    values: Iterable[float],
    seed: int = 0,
    n_samples: int = 200,
    alpha: float = 0.1,
) -> tuple[float, float]:
    values = np.array(list(values), dtype=float)
    if values.size == 0:
        return 0.0, 0.0
    rng = np.random.default_rng(seed)
    samples = rng.choice(values, size=(n_samples, values.size), replace=True)
    means = samples.mean(axis=1)
    lo = float(np.quantile(means, alpha / 2.0))
    hi = float(np.quantile(means, 1.0 - alpha / 2.0))
    return lo, hi


def compute_quality_score(cloud_frac: float, sar_available: bool, ais_coverage: float) -> float:
    cloud_free = max(0.0, 1.0 - cloud_frac)
    sar_score = 1.0 if sar_available else 0.4
    coverage = float(np.clip(ais_coverage, 0.0, 1.0))
    return float(np.clip(0.4 * coverage + 0.3 * sar_score + 0.3 * cloud_free, 0.0, 1.0))


def compute_indices(
    inputs: WeeklyInput,
    baselines: dict[str, float] | None = None,
    model_version: str = "dev",
) -> WeeklyIndices:
    baselines = baselines or {
        "exports_bbl": 10_000_000,
        "congestion": 500.0,
        "floating": 20.0,
    }

    exports_idx = _scale(inputs.capacity_est_bbl, baselines["exports_bbl"])
    congestion_raw = inputs.anchored_count * inputs.median_dwell_hours
    congestion_idx = _scale(congestion_raw, baselines["congestion"])
    floating_idx = _scale(inputs.floating_count, baselines["floating"])

    storage_idx = float(np.clip(50.0 + 50.0 * inputs.storage_change_score, 0.0, 100.0))

    tightness = (
        0.4 * (100.0 - storage_idx)
        + 0.2 * (100.0 - floating_idx)
        + 0.2 * (100.0 - congestion_idx)
        + 0.2 * exports_idx
    )
    tightness_idx = float(np.clip(tightness, 0.0, 100.0))

    quality_score = compute_quality_score(
        cloud_frac=inputs.cloud_frac,
        sar_available=inputs.sar_available,
        ais_coverage=inputs.ais_coverage,
    )

    lo, hi = bootstrap_ci(
        [exports_idx, congestion_idx, floating_idx, storage_idx, tightness_idx]
    )

    return WeeklyIndices(
        hub_id=inputs.hub_id,
        week=inputs.week,
        storage_idx=storage_idx,
        exports_idx=exports_idx,
        congestion_idx=congestion_idx,
        floating_idx=floating_idx,
        tightness_idx=tightness_idx,
        conf_lo=lo,
        conf_hi=hi,
        quality_score=quality_score,
        model_version=model_version,
    )
