"""
backend/app/auth/schemas.py
Pydantic v2 schemas for authentication, credentials, and token payloads.
"""
from datetime import date
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel, EmailStr, Field


class PatientDocumentUpload(BaseModel):
    document_name: str = Field(..., min_length=1, description="Original file name e.g. prescription_nov2025.pdf")
    document_type: str = Field(default="Prescription", description="Prescription, Lab Report, Discharge Summary, Clinical Record, Imaging, Other")
    file_format: str = Field(default="PDF", description="PDF, PNG, JPEG, JPG")
    file_size_bytes: Optional[int] = Field(default=None, description="Size in bytes")
    data_base64: Optional[str] = Field(default=None, description="Base64 encoded file data if transmitted inline")
    notes: Optional[str] = Field(default=None, description="Optional patient notes regarding the document")


class PatientRegisterRequest(BaseModel):
    first_name: str = Field(..., min_length=1)
    last_name: str = Field(..., min_length=1)
    email: EmailStr = Field(...)
    password: str = Field(..., min_length=6)
    phone: str = Field(..., min_length=5)
    date_of_birth: Optional[date] = None
    gender: str = Field(default="Male")
    blood_group: Optional[str] = Field(default="O+")
    address: Optional[str] = None
    emergency_contact_name: Optional[str] = None
    emergency_contact_phone: Optional[str] = None
    initial_allergies: Optional[List[str]] = Field(default_factory=list)
    chronic_conditions: Optional[List[str]] = Field(default_factory=list)
    uploaded_documents: Optional[List[PatientDocumentUpload]] = Field(default_factory=list)


class LoginRequest(BaseModel):
    email: EmailStr = Field(..., description="User email (accepts @hospital.com and @aihms.in)")
    password: str = Field(..., min_length=1, description="Plaintext password")


class UserSummary(BaseModel):
    id: UUID
    email: EmailStr
    first_name: str
    last_name: Optional[str] = None
    role: str
    patient_id: Optional[UUID] = None
    doctor_id: Optional[UUID] = None
    is_active: bool

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int = 900  # 15 minutes in seconds
    user: UserSummary


class RefreshTokenRequest(BaseModel):
    refresh_token: Optional[str] = Field(None, description="Optional body refresh token if not in cookie")


class CurrentUser(BaseModel):
    id: UUID
    email: str
    first_name: str
    last_name: Optional[str] = None
    role: str
    patient_id: Optional[UUID] = None
    doctor_id: Optional[UUID] = None
    is_active: bool


class CareScopeContext(BaseModel):
    patient_id: UUID
    actor_user_id: UUID
    actor_role: str
    is_break_glass: bool
    break_glass_reason: Optional[str] = None

