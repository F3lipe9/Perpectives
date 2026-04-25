import logging
import os
from datetime import timezone
from pathlib import Path

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.admin import router as admin_router
from app.routes.articles import router as articles_router
from app.routes.stories import router as stories_router
from app.routes.summaries import router as summaries_router
from app.services.clustering import run_clustering
from app.services.ingestion import run_ingest_cycle

LOGGER = logging.getLogger(__name__)
INGEST_INTERVAL_MINUTES = int(os.getenv("INGEST_INTERVAL_MINUTES", "60"))
SCHEDULER = BackgroundScheduler(timezone=timezone.utc)


def _load_env_file() -> None:
    env_path = Path(__file__).resolve().parents[1] / ".env"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ and value:
            os.environ[key] = value


_load_env_file()

app = FastAPI(title="Perspectives API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(stories_router)
app.include_router(articles_router)
app.include_router(summaries_router)
app.include_router(admin_router)


def _run_pipeline_cycle() -> None:
    inserted_count = run_ingest_cycle()
    clustering_result = run_clustering()
    LOGGER.info(
        "Pipeline cycle completed: inserted=%s assigned=%s created=%s stories_updated=%s",
        inserted_count,
        clustering_result.get("assigned", 0),
        clustering_result.get("created", 0),
        clustering_result.get("stories_updated", 0),
    )


@app.on_event("startup")
def startup_scheduler() -> None:
    if not SCHEDULER.running:
        SCHEDULER.add_job(
            _run_pipeline_cycle,
            trigger="interval",
            minutes=INGEST_INTERVAL_MINUTES,
            id="ingest_cluster_cycle",
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )
        SCHEDULER.start()
        LOGGER.info("APScheduler started with %s minute interval", INGEST_INTERVAL_MINUTES)


@app.on_event("shutdown")
def shutdown_scheduler() -> None:
    if SCHEDULER.running:
        SCHEDULER.shutdown(wait=False)
        LOGGER.info("APScheduler stopped")


@app.get("/")
def health_check() -> dict[str, str]:
    return {"status": "ok"}
