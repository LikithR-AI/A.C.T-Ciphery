from fastapi import APIRouter

from backend.app.api.v1 import (
    auth,
    bank,
    cybersecurity,
    datasets,
    evidence,
    health,
    integrity,
    maintenance,
    models,
    reports,
    training,
    website,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(bank.router)
api_router.include_router(evidence.router)
api_router.include_router(integrity.router)
api_router.include_router(maintenance.router)
api_router.include_router(cybersecurity.router)
api_router.include_router(datasets.router)
api_router.include_router(models.router)
api_router.include_router(training.router)
api_router.include_router(reports.router)
api_router.include_router(website.router)
