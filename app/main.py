import time
import uuid
from pathlib import Path

import structlog
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.config import settings
from app.couriers.router import router as couriers_router
from app.db import engine
from app.errors import DomainError
from app.logging_config import configure_logging
from app.orders.router import router as orders_router
from app.tracking.router import router as tracking_router

configure_logging(settings.log_level)
log = structlog.get_logger("app")

WEB_DIR = Path(__file__).parent / "web"

app = FastAPI(title="Kuryer İzləmə API", version=settings.app_version)
app.include_router(couriers_router)
app.include_router(orders_router)
app.include_router(tracking_router)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Hər sorğu üçün bir JSON log sətri: request_id, metod, yol, status, müddət."""
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(request_id=request_id)

    started = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - started) * 1000, 1)

    log.info(
        "request",
        method=request.method,
        path=request.url.path,
        status=response.status_code,
        duration_ms=duration_ms,
    )
    response.headers["X-Request-ID"] = request_id
    return response


@app.exception_handler(DomainError)
async def handle_domain_error(request: Request, exc: DomainError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.code, "detail": exc.message},
    )


@app.get("/health", tags=["ops"])
def health() -> JSONResponse:
    """Tətbiq və baza işləyirsə 200, baza əlçatan deyilsə 503. Cavabda tətbiqin versiyası da var."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        log.exception("health_check_failed")
        return JSONResponse(
            status_code=503,
            content={"status": "error", "database": "down", "version": settings.app_version},
        )
    return JSONResponse(content={"status": "ok", "database": "ok", "version": settings.app_version})


# --- Veb interfeys: hər rol üçün ayrıca statik HTML səhifə, hamısı eyni API-ni çağırır ---

app.mount("/static", StaticFiles(directory=WEB_DIR / "static"), name="static")


@app.get("/", include_in_schema=False)
def home_page() -> FileResponse:
    return FileResponse(WEB_DIR / "home.html")


@app.get("/dispetcer", include_in_schema=False)
def dispatcher_page() -> FileResponse:
    return FileResponse(WEB_DIR / "dispatcher.html")


@app.get("/kuryer", include_in_schema=False)
def courier_page() -> FileResponse:
    return FileResponse(WEB_DIR / "courier.html")


@app.get("/izle", include_in_schema=False)
def tracking_page() -> FileResponse:
    return FileResponse(WEB_DIR / "track.html")
