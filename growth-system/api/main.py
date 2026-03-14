"""
FastAPI Application – Growth Marketing System
Entry point: uvicorn api.main:app --reload
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import time

from config.settings import settings
from database.connection import init_db
from modules.scheduler.scheduler import GrowthScheduler
from utils.logger import get_logger

logger = get_logger("api")
scheduler = GrowthScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("app_starting", mode=settings.OPERATION_MODE, env=settings.ENVIRONMENT)
    init_db()
    scheduler.start()
    yield
    # Shutdown
    scheduler.stop()
    logger.info("app_stopped")


app = FastAPI(
    title="Growth Marketing System – Milano Real Estate",
    description="Sistema semi-autonomo di growth marketing per agenzia immobiliare a Milano",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production: restrict to Replit domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    duration = round((time.time() - start) * 1000, 1)
    logger.info("http_request", method=request.method, path=request.url.path, status=response.status_code, duration_ms=duration)
    return response


# ---- Import routes ----
from api.routes import (
    leads, campaigns, landing, analytics,
    decisions, signals, competitors, experiments, reports, health
)

app.include_router(health.router, tags=["System"])
app.include_router(leads.router, prefix="/api/leads", tags=["Leads"])
app.include_router(campaigns.router, prefix="/api/campaigns", tags=["Campaigns"])
app.include_router(landing.router, prefix="/api/landing", tags=["Landing Pages"])
app.include_router(analytics.router, prefix="/api/analytics", tags=["Analytics"])
app.include_router(decisions.router, prefix="/api/decisions", tags=["Decision Engine"])
app.include_router(signals.router, prefix="/api/signals", tags=["Sale Signals"])
app.include_router(competitors.router, prefix="/api/competitors", tags=["Competitor Analysis"])
app.include_router(experiments.router, prefix="/api/experiments", tags=["A/B Experiments"])
app.include_router(reports.router, prefix="/api/reports", tags=["Reports"])


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error("unhandled_exception", path=request.url.path, error=str(exc))
    return JSONResponse(status_code=500, content={"error": "internal_server_error", "detail": str(exc)})
