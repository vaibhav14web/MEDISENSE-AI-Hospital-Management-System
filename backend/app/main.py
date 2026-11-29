"""
backend/app/main.py
FastAPI application entrypoint for AI-HMS.
Initializes CORS, cross-platform hardware-agnostic concurrency primitives,
and registers Phase 1 (Auth, Patient, Nurse, Doctor) & Phase 2 (AI Jobs, Tri-Modal AI) routers.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.ai.job_manager import (
    CPU_WORKER_COUNT,
    cpu_executor,
    detect_compute_device,
    gpu_inference_lock,
    router as ai_jobs_router,
    shutdown_cpu_pool,
)
from backend.app.auth.auth_router import router as auth_router
from backend.app.config import settings
from backend.app.routers.admin import router as admin_router
from backend.app.routers.ai import router as ai_suite_router
from backend.app.routers.doctor import router as doctor_router
from backend.app.routers.nurse import router as nurse_router
from backend.app.routers.patient import router as patient_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager for setup and graceful resource cleanup.
    """
    yield
    shutdown_cpu_pool(wait=False)


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Routers
app.include_router(auth_router)
app.include_router(patient_router)
app.include_router(nurse_router)
app.include_router(doctor_router)
app.include_router(admin_router)
app.include_router(ai_jobs_router)
app.include_router(ai_suite_router)


@app.get("/")
async def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "online",
        "compute_device": detect_compute_device(),
        "cpu_workers": CPU_WORKER_COUNT,
        "cuda_semaphore_active": gpu_inference_lock is not None,
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "compute_device": detect_compute_device(),
        "cpu_workers": CPU_WORKER_COUNT,
    }
