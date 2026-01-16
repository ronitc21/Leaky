from __future__ import annotations

from dataclasses import dataclass


@dataclass
class CalibrationResult:
    baseline_exports_bbl: float
    baseline_congestion: float
    baseline_floating: float


def calibrate_baselines() -> CalibrationResult:
    return CalibrationResult(
        baseline_exports_bbl=10_000_000,
        baseline_congestion=500.0,
        baseline_floating=20.0,
    )
