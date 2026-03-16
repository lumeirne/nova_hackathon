"""
CityPulse Backend — Main FastAPI application.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import CORS_ORIGINS, UPLOADS_DIR
from app.database import init_db
from app.logging_config import setup_logging, LOG_FILE_PATH
from app.seed import seed_database

# Configure logging once for whole app (console + file)
setup_logging()
logger = logging.getLogger("citypulse")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    logger.info("CityPulse backend starting...")
    logger.info("Log file: %s", LOG_FILE_PATH)
    init_db()
    seed_database()
    logger.info("✅ Database initialised and seeded.")
    yield
    logger.info("CityPulse backend shutting down.")


app = FastAPI(
    title="CityPulse API",
    description="Multi-Agent Urban Issue Resolution System",
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ──
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Static files (uploaded images) ──
app.mount("/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")

# ── Routers ──
from app.routers import reports, issues, dashboard, departments  # noqa: E402

app.include_router(reports.router)
app.include_router(issues.router)
app.include_router(dashboard.router)
app.include_router(departments.router)


@app.get("/api/health")
def health_check():
    return {"status": "healthy", "service": "CityPulse API"}
