from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os
import logging

from app.api import (
    admin,
    ai,
    analytics,
    articles,
    auth,
    booking,
    calendar,
    certificates,
    expenses,
    feedback,
    marketing,
    marketing_quarters,
    plans,
    portfolio,
    posts,
    promo,
    question,
    traffic_sources,
    clients,
    visits,
    credit,
)
from app.core.config import settings
from app.core.logging_settings import setup_logging
from app.core.rate_limiting import setup_rate_limit
from app.core.middleware import log_requests
from app.services.digest_scheduler import start_digest_scheduler, stop_digest_scheduler

# Настройка логирования (до создания приложения)
setup_logging()
logger = logging.getLogger(__name__)


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
)

# === Middleware ===

# CORS – разрешаем доступ с фронтенда
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,  # список из config.py
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Кастомное логирование запросов (время ответа, метод, путь)
app.middleware("http")(log_requests)

# === Rate limiting ===
if settings.RATE_LIMIT_ENABLED:
    setup_rate_limit(app)

# === СТАТИКА ===
os.makedirs("static", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

# === Роутеры ===
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(portfolio.router, prefix=settings.API_V1_STR)
app.include_router(posts.router, prefix=settings.API_V1_STR)
app.include_router(articles.router, prefix=settings.API_V1_STR)
app.include_router(booking.router, prefix=settings.API_V1_STR)
app.include_router(promo.router, prefix=settings.API_V1_STR)
app.include_router(certificates.router, prefix=settings.API_V1_STR)
app.include_router(ai.router, prefix=settings.API_V1_STR)
app.include_router(admin.router, prefix=settings.API_V1_STR)
app.include_router(calendar.router, prefix=settings.API_V1_STR)
app.include_router(analytics.router, prefix=settings.API_V1_STR)
app.include_router(expenses.router, prefix=settings.API_V1_STR)
app.include_router(marketing.router, prefix=settings.API_V1_STR)
app.include_router(marketing_quarters.router, prefix=settings.API_V1_STR)
app.include_router(plans.router, prefix=settings.API_V1_STR)
app.include_router(traffic_sources.router, prefix=settings.API_V1_STR)
app.include_router(clients.router, prefix=settings.API_V1_STR)
app.include_router(visits.router, prefix=settings.API_V1_STR)
app.include_router(credit.router, prefix=settings.API_V1_STR)
app.include_router(feedback.router, prefix=settings.API_V1_STR)
app.include_router(question.router, prefix=settings.API_V1_STR)


@app.get("/")
def root():
    return {"message": "Makeup Service API"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.on_event("startup")
async def startup_event():
    logger.info(f"Starting {settings.PROJECT_NAME} v{settings.VERSION}")
    logger.info(f"Debug mode: {settings.DEBUG}")
    start_digest_scheduler()


@app.on_event("shutdown")
async def shutdown_event():
    await stop_digest_scheduler()
