"""Main FastAPI application entry point for CHESSPULSE (read-only + rate limiting)."""

from __future__ import annotations

import logging
import time
from collections import defaultdict, deque
from typing import Deque, Dict

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.app.api.routes import router as api_router
from api.app.core.config import get_settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("chesspulse.api")

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Read-Only Chess Game Analysis API (FIDE World Championship 2026: Sindarov vs Gukesh D)",
)

_DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "https://fwcc-ui-2026.vercel.app",
    "https://fwcc-2026.vercel.app",
]
_env_origins = [
    o.strip().strip("\"'").rstrip("/")
    for o in settings.cors_origins.split(",")
    if o.strip()
]
origins = list(dict.fromkeys([*_DEFAULT_CORS_ORIGINS, *_env_origins]))
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["GET", "OPTIONS"],
    allow_headers=["Accept", "Content-Type"],
)

_request_buckets: Dict[str, Deque[float]] = defaultdict(deque)


@app.middleware("http")
async def rate_limit_and_log_middleware(request: Request, call_next):
    t0 = time.perf_counter()
    client_host = request.client.host if request.client else "unknown"
    limit = settings.rate_limit_per_minute

    if limit > 0 and client_host not in ("testclient",):
        now = time.monotonic()
        bucket = _request_buckets[client_host]
        while bucket and (now - bucket[0]) > 60.0:
            bucket.popleft()
        if len(bucket) >= limit:
            logger.warning("rate_limit_exceeded path=%s", request.url.path)
            return JSONResponse(
                status_code=429,
                content={"detail": "Terlalu banyak permintaan. Silakan coba lagi sebentar."},
            )
        bucket.append(now)

    response = await call_next(request)
    duration_ms = round((time.perf_counter() - t0) * 1000.0, 1)
    # Log request metadata without sensitive headers or payloads (PRD Sec 10.6)
    logger.info(
        "method=%s path=%s status=%d duration_ms=%.1f",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
    )
    return response


@app.get("/", tags=["system"])
def root():
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "health": "/api/health",
    }


app.include_router(api_router)
