from datetime import date

from ml.fusion.compute_indices import WeeklyInput, compute_indices


def test_compute_indices_bounds():
    inputs = WeeklyInput(
        hub_id="cushing",
        week=date(2024, 1, 1),
        capacity_est_bbl=5_000_000,
        anchored_count=5,
        median_dwell_hours=20.0,
        floating_count=2,
        storage_change_score=0.2,
        cloud_frac=0.3,
        sar_available=True,
        ais_coverage=1.0,
    )
    indices = compute_indices(inputs, model_version="test")
    assert 0.0 <= indices.storage_idx <= 100.0
    assert 0.0 <= indices.tightness_idx <= 100.0
    assert indices.conf_hi >= indices.conf_lo
