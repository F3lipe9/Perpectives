from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.services.clustering import run_clustering
from app.services.ingestion import run_ingest_cycle

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/ingest")
def ingest_and_cluster() -> dict[str, int]:
    try:
        inserted_count = run_ingest_cycle()
        clustering_result = run_clustering()
    except Exception as exc:  # pragma: no cover - orchestration failure path
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return {
        "articles_inserted": inserted_count,
        **clustering_result,
    }
