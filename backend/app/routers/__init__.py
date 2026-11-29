"""
API Routers Package
"""
from backend.app.routers.doctor import router as doctor_router
from backend.app.routers.patient import router as patient_router

__all__ = ["doctor_router", "patient_router"]

