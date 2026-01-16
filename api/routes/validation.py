from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from api.db import get_db
from api.schemas import ValidationResponse, ValidationScore


router = APIRouter(prefix="/v1/validation", tags=["validation"])


@router.get("", response_model=ValidationResponse)
def get_validation(
    scope: str = Query("hub", pattern="^(hub|region|global)$"),
    id: str | None = None,
    db: Session = Depends(get_db),
):
    if scope in {"hub", "region"} and not id:
        raise HTTPException(status_code=400, detail="id is required for hub/region scope")

    run_query = text(
        """
        SELECT run_id, model_version, created_at
        FROM validation_runs
        ORDER BY created_at DESC
        LIMIT 1
        """
    )
    run = db.execute(run_query).mappings().first()
    if not run:
        raise HTTPException(status_code=404, detail="No validation runs found")

    results_query = text(
        """
        SELECT metric_name, corr, dir_acc, mae, coverage, best_lag
        FROM validation_results
        WHERE run_id = :run_id
          AND scope = :scope
          AND scope_id = :scope_id
        ORDER BY metric_name
        """
    )
    scope_id = id or "global"
    rows = db.execute(
        results_query,
        {"run_id": run["run_id"], "scope": scope, "scope_id": scope_id},
    ).mappings().all()

    scores = [ValidationScore(**row) for row in rows]
    return ValidationResponse(
        scope=scope,
        scope_id=scope_id,
        model_version=run["model_version"],
        created_at=run["created_at"],
        scores=scores,
    )
