from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.logging import setup_logging, get_logger
from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(settings.LOG_LEVEL)
    logger = get_logger("main")
    logger.info("Starting auditory-fund backend")
    yield
    logger.info("Shutting down")


app = FastAPI(
    title="Auditory Fund Recommendation System",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health")
async def health_check():
    return {"status": "ok"}


@app.get("/api/v1/health")
async def health_check_v1():
    return {"status": "ok"}


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger = get_logger("errors")
    logger.error("Unhandled exception", path=request.url.path, error=str(exc))
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "internal_error", "message": "Internal server error"}},
    )


from app.api.v1 import schedule, classrooms, directories, incidents, lessons, recommendations, bookings, admin, changelog

api_prefix = "/api/v1"

app.include_router(schedule.router, prefix=api_prefix)
app.include_router(classrooms.router, prefix=api_prefix)
app.include_router(directories.router, prefix=api_prefix)
app.include_router(incidents.router, prefix=api_prefix)
app.include_router(lessons.router, prefix=api_prefix)
app.include_router(recommendations.router, prefix=api_prefix)
app.include_router(bookings.router, prefix=api_prefix)
app.include_router(admin.router, prefix=api_prefix)
app.include_router(changelog.router, prefix=api_prefix)
