from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass
class ModelVersion:
    version: str
    created_at: datetime
    notes: str | None = None


def current_model_version() -> ModelVersion:
    stamp = datetime.utcnow().strftime("%Y%m%d")
    return ModelVersion(version=f"{stamp}_dev", created_at=datetime.utcnow())
