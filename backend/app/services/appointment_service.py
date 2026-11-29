"""
backend/app/services/appointment_service.py
Production-grade Appointment Validation, Concurrency Control, and Booking Integrity Service (APPT-002).

Enforces:
1. Hospital timezone normalization (Asia/Kolkata default) and strict date/time validation (no past dates, 90-day horizon).
2. Doctor existence, active status, and doctor availability schedule matching (day of week, start/end time, slot duration alignment).
3. Patient identity verification, active status, and deterministic emergency circuit-breaker lockout.
4. Database-level concurrency control via row-level locking (FOR UPDATE) and unique index conflict detection.
5. Conflict prevention for both doctor overlapping appointments and patient overlapping appointments.
6. Database-backed idempotency protection across concurrent duplicate requests with payload mismatch rejection.
7. Safe transactional cancellation and rescheduling with automatic slot release and audit logging.
"""
from __future__ import annotations

import hashlib
import json
import logging
from datetime import datetime, time, timedelta, timezone
from typing import Any, Dict, Optional, Tuple
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config import settings

logger = logging.getLogger("appointment_service")

MAX_BOOKING_HORIZON_DAYS: int = 90


def get_hospital_timezone() -> ZoneInfo:
    """Resolve configured hospital timezone or fail-safe to Asia/Kolkata."""
    try:
        return ZoneInfo(getattr(settings, "HOSPITAL_TIMEZONE", "Asia/Kolkata"))
    except Exception:
        return ZoneInfo("Asia/Kolkata")


def normalize_and_validate_datetime(sched_time: Optional[datetime]) -> Tuple[datetime, datetime]:
    """
    Normalizes scheduled_at into UTC and localized hospital timezone.
    Validates that:
    1. Timestamp is present.
    2. Timestamp is strictly in the future (not in the past).
    3. Timestamp does not exceed maximum booking horizon (90 days).
    Returns (sched_utc, sched_local).
    """
    if sched_time is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "MISSING_SCHEDULED_TIME",
                "message": "Appointment scheduled_at timestamp is required.",
            },
        )

    hospital_tz = get_hospital_timezone()

    # Normalize tzinfo
    if sched_time.tzinfo is None:
        # Naive datetime: interpret as local hospital time
        sched_local = sched_time.replace(tzinfo=hospital_tz)
        sched_utc = sched_local.astimezone(timezone.utc)
    else:
        sched_utc = sched_time.astimezone(timezone.utc)
        sched_local = sched_time.astimezone(hospital_tz)

    now_utc = datetime.now(timezone.utc)
    if sched_utc <= now_utc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "PAST_APPOINTMENT_NOT_ALLOWED",
                "message": "Cannot book appointments in the past. Please choose a future date and time.",
            },
        )

    max_horizon_utc = now_utc + timedelta(days=MAX_BOOKING_HORIZON_DAYS)
    if sched_utc > max_horizon_utc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "BOOKING_HORIZON_EXCEEDED",
                "message": (
                    f"Appointments cannot be booked more than {MAX_BOOKING_HORIZON_DAYS} days in advance. "
                    f"Please select an earlier date."
                ),
            },
        )

    return sched_utc, sched_local


async def verify_patient_eligibility(db: AsyncSession, patient_id: UUID) -> Dict[str, Any]:
    """
    Verifies patient identity exists, is active, and is not locked by an acute emergency triage escalation.
    """
    pat_res = await db.execute(
        text(
            """
            SELECT p.id, p.user_id, u.is_active
            FROM clinical.patients p
            JOIN auth.users u ON u.id = p.user_id
            WHERE p.id = :pid
            """
        ),
        {"pid": patient_id},
    )
    pat_row = pat_res.mappings().first()
    if not pat_row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "PATIENT_NOT_FOUND",
                "message": "Patient record not found.",
            },
        )
    if pat_row["is_active"] is False:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "PATIENT_INACTIVE",
                "message": "Patient account is inactive. Please contact hospital administration.",
            },
        )

    # Emergency Circuit-Breaker Check (Fail-closed per CLIN-001)
    esc_check = await db.execute(
        text(
            """
            SELECT id, triggered_by_rule
            FROM clinical.triage_escalations
            WHERE patient_id = :pid AND status = 'unacknowledged' AND urgency_level = 'EMERGENCY'
            LIMIT 1
            """
        ),
        {"pid": patient_id},
    )
    active_esc = esc_check.mappings().first()
    if active_esc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "EMERGENCY_CIRCUIT_BREAKER_ACTIVE",
                "message": "Routine OPD slot booking is disabled while an acute EMERGENCY triage escalation is active. Proceed to Emergency Casualty / Call 108.",
                "escalation_id": str(active_esc["id"]),
                "persistence_status": "COMMITTED",
            },
        )

    # 2. Distributed Shared Emergency-Lock Check (CLIN-001 Hardened)
    from backend.app.safety.distributed_emergency_lock import (
        distributed_emergency_lock_store,
        SharedLockStoreError,
    )
    from backend.app.safety.emergency_escalation import emergency_circuit_breaker_registry

    try:
        shared_lock = await distributed_emergency_lock_store.get_active_lock(patient_id, db=db)
    except SharedLockStoreError as store_exc:
        logger.critical(
            "[CLIN-001/SAFETY] Shared emergency lock store outage during appointment validation for patient %s: %s. FAILING CLOSED.",
            patient_id,
            store_exc,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "EMERGENCY_LOCK_STORE_UNAVAILABLE",
                "message": "Routine OPD slot booking is temporarily suspended because emergency circuit-breaker verification is offline. Please retry shortly or contact Casualty / Call 108.",
            },
        )
    except Exception as exc:
        logger.critical(
            "[CLIN-001/SAFETY] Unexpected shared lock store failure for patient %s: %s. FAILING CLOSED.",
            patient_id,
            exc,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "EMERGENCY_LOCK_STORE_UNAVAILABLE",
                "message": "Routine OPD slot booking is temporarily suspended because emergency circuit-breaker verification encountered an error. Please retry shortly or contact Casualty / Call 108.",
            },
        )

    if shared_lock is not None:
        is_pf = shared_lock.get("persistence_failed", True)
        if not is_pf and not active_esc:
            # Escalation was committed and has since been acknowledged in DB: release lock
            await distributed_emergency_lock_store.release_lock(patient_id, db=db)
        else:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "EMERGENCY_CIRCUIT_BREAKER_ACTIVE",
                    "message": "Routine OPD slot booking is disabled while an acute EMERGENCY triage escalation is active. Proceed to Emergency Casualty / Call 108.",
                    "escalation_id": str(shared_lock.get("event_id")) if not is_pf else None,
                    "persistence_status": shared_lock.get("lifecycle_status", "PERSISTENCE_FAILED"),
                    "requires_clinical_review": shared_lock.get("requires_clinical_review", False),
                },
            )

    # Local registry secondary check (optional local read optimization)
    if emergency_circuit_breaker_registry.is_locked(patient_id):
        lock_info = emergency_circuit_breaker_registry.get_lock(patient_id) or {}
        if lock_info.get("persistence_failed", True) or active_esc:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "EMERGENCY_CIRCUIT_BREAKER_ACTIVE",
                    "message": "Routine OPD slot booking is disabled while an acute EMERGENCY triage escalation is active. Proceed to Emergency Casualty / Call 108.",
                    "escalation_id": None,
                    "persistence_status": lock_info.get("lifecycle_status", "PERSISTENCE_FAILED"),
                },
            )
        else:
            emergency_circuit_breaker_registry.release_lock(patient_id)

    return dict(pat_row)


async def verify_doctor_and_availability(
    db: AsyncSession,
    doctor_id: Optional[UUID],
    sched_local: datetime,
) -> Tuple[UUID, int]:
    """
    Verifies that doctor exists, is active, and has configured OPD hours matching the requested local date/time.
    Returns (resolved_doctor_id, slot_duration_minutes).
    """
    if doctor_id is None:
        doc_res = await db.execute(
            text(
                """
                SELECT d.id, u.is_active
                FROM hospital.doctors d
                JOIN auth.users u ON u.id = d.user_id
                WHERE u.is_active = TRUE
                ORDER BY d.created_at ASC
                LIMIT 1
                """
            )
        )
        doc_row = doc_res.mappings().first()
        if not doc_row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "DOCTOR_NOT_FOUND", "message": "No active physicians found in hospital.doctors."},
            )
        resolved_doctor_id = doc_row["id"]
    else:
        doc_res = await db.execute(
            text(
                """
                SELECT d.id, u.first_name, u.last_name, u.is_active
                FROM hospital.doctors d
                JOIN auth.users u ON u.id = d.user_id
                WHERE d.id = :did
                """
            ),
            {"did": doctor_id},
        )
        doc_row = doc_res.mappings().first()
        if not doc_row:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "DOCTOR_NOT_FOUND", "message": "Selected physician does not exist."},
            )
        if doc_row["is_active"] is False:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"code": "DOCTOR_INACTIVE", "message": "Selected physician is currently inactive."},
            )
        resolved_doctor_id = doc_row["id"]

    # Calculate day of week (PostgreSQL convention: 0=Sunday, 1=Monday, ..., 6=Saturday)
    dow = (sched_local.weekday() + 1) % 7
    local_date = sched_local.date()
    local_time = sched_local.time()

    # Query active availability schedules for this doctor on this day
    avails_res = await db.execute(
        text(
            """
            SELECT DISTINCT start_time, end_time, slot_duration_minutes,
                   effective_start_date, effective_end_date
            FROM hospital.doctor_availability
            WHERE doctor_id = :did AND day_of_week = :dow AND is_active = TRUE
            """
        ),
        {"did": resolved_doctor_id, "dow": dow},
    )
    avails = avails_res.mappings().all()

    if not avails:
        day_name = sched_local.strftime("%A")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "DOCTOR_UNAVAILABLE_ON_DAY",
                "message": f"Selected physician has no scheduled OPD availability on {day_name}s.",
            },
        )

    matched_avail = None
    for avail in avails:
        # Check effective date constraints
        if avail["effective_start_date"] and local_date < avail["effective_start_date"]:
            continue
        if avail["effective_end_date"] and local_date > avail["effective_end_date"]:
            continue

        start_t = avail["start_time"]
        end_t = avail["end_time"]

        # Check if local_time falls inside the working window
        if start_t <= local_time < end_t:
            matched_avail = avail
            break

    if not matched_avail:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "OUTSIDE_WORKING_HOURS",
                "message": (
                    f"Requested appointment time ({local_time.strftime('%H:%M')}) is outside "
                    f"the physician's configured working hours."
                ),
            },
        )

    duration = matched_avail["slot_duration_minutes"] or 20
    start_t = matched_avail["start_time"]
    end_t = matched_avail["end_time"]

    # Slot alignment check: must align with slot_duration_minutes from start_time
    minutes_from_start = (local_time.hour * 60 + local_time.minute) - (start_t.hour * 60 + start_t.minute)
    if minutes_from_start % duration != 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INVALID_SLOT_ALIGNMENT",
                "message": (
                    f"Requested time {local_time.strftime('%H:%M')} does not align with the physician's "
                    f"{duration}-minute slot boundaries starting at {start_t.strftime('%H:%M')}."
                ),
            },
        )

    # Check appointment duration does not spill past working hours end_time
    total_window_minutes = (end_t.hour * 60 + end_t.minute) - (start_t.hour * 60 + start_t.minute)
    if minutes_from_start + duration > total_window_minutes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "OUTSIDE_WORKING_HOURS",
                "message": "Appointment slot duration exceeds physician's OPD shift end time.",
            },
        )

    return resolved_doctor_id, duration


def compute_request_hash(doctor_id: UUID, sched_utc: datetime, reason: str, notes: Optional[str]) -> str:
    """Generates canonical SHA-256 hash for idempotency validation."""
    canonical_str = f"{doctor_id}:{sched_utc.isoformat()}:{reason.strip()}:{(notes or '').strip()}"
    return hashlib.sha256(canonical_str.encode("utf-8")).hexdigest()


def compute_reschedule_request_hash(
    appointment_id: UUID,
    sched_utc: datetime,
    reason: Optional[str],
) -> str:
    """Generates canonical SHA-256 hash for reschedule idempotency validation."""
    canonical_str = f"reschedule:{appointment_id}:{sched_utc.isoformat()}:{(reason or '').strip()}"
    return hashlib.sha256(canonical_str.encode("utf-8")).hexdigest()


async def check_idempotency_key(
    db: AsyncSession,
    patient_id: UUID,
    idempotency_key: Optional[str],
    expected_hash: str,
) -> Optional[Tuple[int, Dict[str, Any]]]:
    """
    Checks if idempotency key has already been processed.
    Returns (cached_status, cached_response) if identical request is replayed.
    Raises HTTP 422 if the same key was used with a different request payload.
    """
    if not idempotency_key:
        return None

    res = await db.execute(
        text(
            """
            SELECT request_hash, response_status, response_body, expires_at
            FROM hospital.idempotency_keys
            WHERE patient_id = :pid AND idempotency_key = :key
            """
        ),
        {"pid": patient_id, "key": idempotency_key},
    )
    row = res.mappings().first()
    if not row:
        return None

    now = datetime.now(timezone.utc)
    if row["expires_at"] and row["expires_at"] < now:
        # Key expired, allow re-execution
        return None

    if row["request_hash"] != expected_hash:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "code": "IDEMPOTENCY_KEY_PAYLOAD_MISMATCH",
                "message": "Idempotency key has already been used with a different request payload.",
            },
        )

    return row["response_status"], row["response_body"]


async def store_idempotency_record(
    db: AsyncSession,
    patient_id: UUID,
    user_id: UUID,
    idempotency_key: Optional[str],
    endpoint: str,
    request_hash: str,
    response_status: int,
    response_body: Dict[str, Any],
) -> None:
    """Stores completed response in hospital.idempotency_keys within the active transaction."""
    if not idempotency_key:
        return

    await db.execute(
        text(
            """
            INSERT INTO hospital.idempotency_keys (
                id, idempotency_key, user_id, patient_id, endpoint,
                request_hash, response_status, response_body
            ) VALUES (
                :id, :key, :uid, :pid, :endpoint,
                :hash, :status, :body
            )
            ON CONFLICT (patient_id, idempotency_key) DO UPDATE
            SET response_body = EXCLUDED.response_body,
                response_status = EXCLUDED.response_status
            """
        ),
        {
            "id": uuid4(),
            "key": idempotency_key,
            "uid": user_id,
            "pid": patient_id,
            "endpoint": endpoint,
            "hash": request_hash,
            "status": response_status,
            "body": json.dumps(response_body),
        },
    )


async def execute_booking_transaction(
    db: AsyncSession,
    patient_id: UUID,
    doctor_id: UUID,
    sched_utc: datetime,
    reason: str,
    notes: Optional[str],
    user_id: UUID,
    idempotency_key: Optional[str],
    request_hash: str,
    slot_duration: int = 20,
) -> Dict[str, Any]:
    """
    Executes appointment creation inside a protected transaction with:
    1. Row-level locks (SELECT FOR UPDATE) on doctor and patient to serialize concurrent booking.
    2. Overlapping appointment interval conflict detection for both doctor and patient.
    3. Database insert with fail-closed GiST exclusion constraint integrity error handling.
    4. Audit trail logging and idempotency record storage.
    """
    sched_end_utc = sched_utc + timedelta(minutes=slot_duration)

    # 1. Acquire row-level locks on doctor and patient rows
    await db.execute(
        text("SELECT id FROM hospital.doctors WHERE id = :did FOR UPDATE"),
        {"did": doctor_id},
    )
    await db.execute(
        text("SELECT id FROM clinical.patients WHERE id = :pid FOR UPDATE"),
        {"pid": patient_id},
    )

    # 1.1 Double-check idempotency key inside serialized transaction lock
    if idempotency_key:
        cached_replay = await check_idempotency_key(
            db=db,
            patient_id=patient_id,
            idempotency_key=idempotency_key,
            expected_hash=request_hash,
        )
        if cached_replay is not None:
            _, cached_body = cached_replay
            return cached_body

    # 2. Check Doctor Active Appointment Conflict (interval overlap check)
    doc_conflict = await db.execute(
        text(
            """
            SELECT id, scheduled_at, scheduled_end_at
            FROM hospital.appointments
            WHERE doctor_id = :did
              AND status = 'scheduled'
              AND tstzrange(scheduled_at, scheduled_end_at, '[)') &&
                  tstzrange(:sched, :sched_end, '[)')
            LIMIT 1
            FOR UPDATE
            """
        ),
        {"did": doctor_id, "sched": sched_utc, "sched_end": sched_end_utc},
    )
    if doc_conflict.first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "DOCTOR_SLOT_UNAVAILABLE",
                "message": "The requested appointment slot is already booked for this physician. Please choose another slot.",
            },
        )

    # 3. Check Patient Active Appointment Conflict (interval overlap check)
    pat_conflict = await db.execute(
        text(
            """
            SELECT id, scheduled_at, scheduled_end_at
            FROM hospital.appointments
            WHERE patient_id = :pid
              AND status = 'scheduled'
              AND tstzrange(scheduled_at, scheduled_end_at, '[)') &&
                  tstzrange(:sched, :sched_end, '[)')
            LIMIT 1
            FOR UPDATE
            """
        ),
        {"pid": patient_id, "sched": sched_utc, "sched_end": sched_end_utc},
    )
    if pat_conflict.first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "PATIENT_SLOT_CONFLICT",
                "message": "You already have an active appointment scheduled during this time window.",
            },
        )

    # 4. Insert Appointment
    appt_id = uuid4()
    try:
        await db.execute(
            text(
                """
                INSERT INTO hospital.appointments (
                    id, patient_id, doctor_id, scheduled_at, duration_minutes, scheduled_end_at, status, reason, notes
                ) VALUES (
                    :id, :pid, :did, :sched, :dur, :sched_end, 'scheduled', :reason, :notes
                )
                """
            ),
            {
                "id": appt_id,
                "pid": patient_id,
                "did": doctor_id,
                "sched": sched_utc,
                "dur": slot_duration,
                "sched_end": sched_end_utc,
                "reason": reason,
                "notes": notes,
            },
        )

        # 5. Insert Appointment Lifecycle Audit Log
        await db.execute(
            text(
                """
                INSERT INTO hospital.appointment_audit_logs (
                    id, appointment_id, patient_id, doctor_id, action,
                    previous_scheduled_at, new_scheduled_at, previous_status, new_status,
                    actor_id, actor_role, reason
                ) VALUES (
                    :audit_id, :appt_id, :pid, :did, 'BOOKED',
                    NULL, :sched, NULL, 'scheduled',
                    :actor_id, 'PATIENT', :reason
                )
                """
            ),
            {
                "audit_id": uuid4(),
                "appt_id": appt_id,
                "pid": patient_id,
                "did": doctor_id,
                "sched": sched_utc,
                "actor_id": user_id,
                "reason": reason,
            },
        )

        response_body = {
            "id": str(appt_id),
            "patient_id": str(patient_id),
            "doctor_id": str(doctor_id),
            "scheduled_at": sched_utc.isoformat(),
            "scheduled_end_at": sched_end_utc.isoformat(),
            "duration_minutes": slot_duration,
            "status": "scheduled",
            "reason": reason,
        }

        # 6. Store Idempotency Record
        if idempotency_key:
            await store_idempotency_record(
                db=db,
                patient_id=patient_id,
                user_id=user_id,
                idempotency_key=idempotency_key,
                endpoint="/api/v1/patient/me/appointments",
                request_hash=request_hash,
                response_status=status.HTTP_201_CREATED,
                response_body=response_body,
            )

        # 7. Commit Transaction
        await db.commit()
        return response_body

    except IntegrityError as ie:
        await db.rollback()
        err_msg = str(ie).lower()
        if "ex_doctor_active_appointment" in err_msg or "idx_uq_doctor_active_appointment" in err_msg or "conflicting key value violates exclusion constraint" in err_msg and "doctor" in err_msg:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "DOCTOR_SLOT_UNAVAILABLE",
                    "message": "The requested appointment interval is already booked for this physician. Please choose another slot.",
                },
            )
        elif "ex_patient_active_appointment" in err_msg or "idx_uq_patient_active_appointment" in err_msg or "conflicting key value violates exclusion constraint" in err_msg and "patient" in err_msg:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "PATIENT_SLOT_CONFLICT",
                    "message": "You already have an active appointment scheduled during this requested time interval.",
                },
            )
        elif "unique constraint" in err_msg:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "DOCTOR_SLOT_UNAVAILABLE",
                    "message": "The requested appointment slot was just booked by another patient. Please select an alternate slot.",
                },
            )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "DATABASE_INTEGRITY_CONFLICT", "message": "Appointment booking conflict detected."},
        )
    except Exception:
        await db.rollback()
        raise


async def cancel_patient_appointment(
    db: AsyncSession,
    appointment_id: UUID,
    patient_id: UUID,
    user_id: UUID,
    reason: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Cancels an active appointment owned by the patient.
    Releases the appointment interval atomically and logs audit trail.
    """
    await db.execute(
        text("SELECT id FROM clinical.patients WHERE id = :pid FOR UPDATE"),
        {"pid": patient_id},
    )

    appt_res = await db.execute(
        text(
            """
            SELECT id, patient_id, doctor_id, scheduled_at, status, reason
            FROM hospital.appointments
            WHERE id = :aid
            FOR UPDATE
            """
        ),
        {"aid": appointment_id},
    )
    appt = appt_res.mappings().first()
    if not appt or appt["patient_id"] != patient_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "UNAUTHORIZED_APPOINTMENT_ACCESS",
                "message": "Appointment not found or you are not authorized to cancel this appointment.",
            },
        )

    current_status = appt["status"]
    if current_status == "cancelled":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "APPOINTMENT_ALREADY_CANCELLED",
                "message": "This appointment has already been cancelled.",
            },
        )
    if current_status == "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "CANNOT_CANCEL_COMPLETED_APPOINTMENT",
                "message": "Cannot cancel an appointment that has already been completed.",
            },
        )

    cancel_reason = reason or "Cancelled by patient via Patient Portal"

    # Update appointment status to cancelled (instantly releases the slot in idx_uq_doctor_active_appointment)
    await db.execute(
        text(
            """
            UPDATE hospital.appointments
            SET status = 'cancelled',
                notes = coalesce(notes, '') || ' [Cancelled: ' || :reason || ']',
                updated_at = NOW()
            WHERE id = :aid
            """
        ),
        {"aid": appointment_id, "reason": cancel_reason},
    )

    # Insert Audit Log
    await db.execute(
        text(
            """
            INSERT INTO hospital.appointment_audit_logs (
                id, appointment_id, patient_id, doctor_id, action,
                previous_scheduled_at, new_scheduled_at, previous_status, new_status,
                actor_id, actor_role, reason
            ) VALUES (
                :audit_id, :aid, :pid, :did, 'CANCELLED',
                :sched, NULL, :prev_status, 'cancelled',
                :actor_id, 'PATIENT', :reason
            )
            """
        ),
        {
            "audit_id": uuid4(),
            "aid": appointment_id,
            "pid": patient_id,
            "did": appt["doctor_id"],
            "sched": appt["scheduled_at"],
            "prev_status": current_status,
            "actor_id": user_id,
            "reason": cancel_reason,
        },
    )

    await db.commit()
    return {
        "id": str(appointment_id),
        "status": "cancelled",
        "message": "Appointment cancelled successfully. The clinical time slot has been released.",
    }


async def reschedule_patient_appointment(
    db: AsyncSession,
    appointment_id: UUID,
    patient_id: UUID,
    user_id: UUID,
    new_scheduled_at: datetime,
    reason: Optional[str] = None,
    idempotency_key: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Reschedules an active appointment to a new date/time slot.
    Validates new slot availability and releases old slot atomically.
    """
    sched_utc, sched_local = normalize_and_validate_datetime(new_scheduled_at)
    await verify_patient_eligibility(db, patient_id)

    request_hash = compute_reschedule_request_hash(
        appointment_id=appointment_id,
        sched_utc=sched_utc,
        reason=reason,
    )

    # Pre-lock idempotency check
    if idempotency_key:
        cached_replay = await check_idempotency_key(
            db=db,
            patient_id=patient_id,
            idempotency_key=idempotency_key,
            expected_hash=request_hash,
        )
        if cached_replay is not None:
            _, cached_body = cached_replay
            return cached_body

    # Lock patient and current appointment
    await db.execute(
        text("SELECT id FROM clinical.patients WHERE id = :pid FOR UPDATE"),
        {"pid": patient_id},
    )

    # Double-check idempotency inside serialized lock
    if idempotency_key:
        cached_replay = await check_idempotency_key(
            db=db,
            patient_id=patient_id,
            idempotency_key=idempotency_key,
            expected_hash=request_hash,
        )
        if cached_replay is not None:
            _, cached_body = cached_replay
            return cached_body

    appt_res = await db.execute(
        text(
            """
            SELECT id, patient_id, doctor_id, scheduled_at, status, reason
            FROM hospital.appointments
            WHERE id = :aid
            FOR UPDATE
            """
        ),
        {"aid": appointment_id},
    )
    appt = appt_res.mappings().first()
    if not appt or appt["patient_id"] != patient_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "UNAUTHORIZED_APPOINTMENT_ACCESS",
                "message": "Appointment not found or you are not authorized to reschedule this appointment.",
            },
        )

    current_status = appt["status"]
    if current_status != "scheduled":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "CANNOT_RESCHEDULE_INACTIVE_APPOINTMENT",
                "message": f"Only scheduled appointments can be rescheduled. Current status: '{current_status}'.",
            },
        )

    doctor_id = appt["doctor_id"]
    _, slot_duration = await verify_doctor_and_availability(db, doctor_id, sched_local)
    sched_end_utc = sched_utc + timedelta(minutes=slot_duration)

    # Lock doctor row
    await db.execute(
        text("SELECT id FROM hospital.doctors WHERE id = :did FOR UPDATE"),
        {"did": doctor_id},
    )

    # Check Doctor Conflict at new slot (excluding self) via interval overlap
    doc_conflict = await db.execute(
        text(
            """
            SELECT id FROM hospital.appointments
            WHERE doctor_id = :did
              AND status = 'scheduled'
              AND id <> :aid
              AND tstzrange(scheduled_at, scheduled_end_at, '[)') &&
                  tstzrange(:sched, :sched_end, '[)')
            LIMIT 1
            FOR UPDATE
            """
        ),
        {"did": doctor_id, "sched": sched_utc, "sched_end": sched_end_utc, "aid": appointment_id},
    )
    if doc_conflict.first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "DOCTOR_SLOT_UNAVAILABLE",
                "message": "The requested new slot is already booked for this physician. Please choose another slot.",
            },
        )

    # Check Patient Conflict at new slot (excluding self) via interval overlap
    pat_conflict = await db.execute(
        text(
            """
            SELECT id FROM hospital.appointments
            WHERE patient_id = :pid
              AND status = 'scheduled'
              AND id <> :aid
              AND tstzrange(scheduled_at, scheduled_end_at, '[)') &&
                  tstzrange(:sched, :sched_end, '[)')
            LIMIT 1
            FOR UPDATE
            """
        ),
        {"pid": patient_id, "sched": sched_utc, "sched_end": sched_end_utc, "aid": appointment_id},
    )
    if pat_conflict.first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "PATIENT_SLOT_CONFLICT",
                "message": "You already have another active appointment scheduled at this time.",
            },
        )

    old_sched = appt["scheduled_at"]
    reschedule_reason = reason or "Patient rescheduled consultation"

    try:
        await db.execute(
            text(
                """
                UPDATE hospital.appointments
                SET scheduled_at = :new_sched,
                    duration_minutes = :dur,
                    scheduled_end_at = :new_sched_end,
                    reason = coalesce(:reason, reason),
                    notes = coalesce(notes, '') || ' [Rescheduled from ' || :old_sched || ']',
                    updated_at = NOW()
                WHERE id = :aid
                """
            ),
            {
                "aid": appointment_id,
                "new_sched": sched_utc,
                "dur": slot_duration,
                "new_sched_end": sched_end_utc,
                "reason": reason,
                "old_sched": str(old_sched),
            },
        )

        # Audit Log
        await db.execute(
            text(
                """
                INSERT INTO hospital.appointment_audit_logs (
                    id, appointment_id, patient_id, doctor_id, action,
                    previous_scheduled_at, new_scheduled_at, previous_status, new_status,
                    actor_id, actor_role, reason
                ) VALUES (
                    :audit_id, :aid, :pid, :did, 'RESCHEDULED',
                    :old_sched, :new_sched, :prev_status, 'scheduled',
                    :actor_id, 'PATIENT', :reason
                )
                """
            ),
            {
                "audit_id": uuid4(),
                "aid": appointment_id,
                "pid": patient_id,
                "did": doctor_id,
                "old_sched": old_sched,
                "new_sched": sched_utc,
                "prev_status": current_status,
                "actor_id": user_id,
                "reason": reschedule_reason,
            },
        )

        response_body = {
            "id": str(appointment_id),
            "patient_id": str(patient_id),
            "doctor_id": str(doctor_id),
            "scheduled_at": sched_utc.isoformat(),
            "scheduled_end_at": sched_end_utc.isoformat(),
            "duration_minutes": slot_duration,
            "status": "scheduled",
            "reason": reason or appt["reason"],
            "message": "Appointment rescheduled successfully.",
        }

        if idempotency_key:
            await store_idempotency_record(
                db=db,
                patient_id=patient_id,
                user_id=user_id,
                idempotency_key=idempotency_key,
                endpoint=f"/api/v1/patient/me/appointments/{appointment_id}/reschedule",
                request_hash=request_hash,
                response_status=status.HTTP_200_OK,
                response_body=response_body,
            )

        await db.commit()

        return response_body

    except IntegrityError as ie:
        await db.rollback()
        err_msg = str(ie).lower()
        if "ex_doctor_active_appointment" in err_msg or "idx_uq_doctor_active_appointment" in err_msg or "conflicting key value violates exclusion constraint" in err_msg and "doctor" in err_msg:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "DOCTOR_SLOT_UNAVAILABLE",
                    "message": "The selected new slot was just booked by another patient.",
                },
            )
        elif "ex_patient_active_appointment" in err_msg or "idx_uq_patient_active_appointment" in err_msg or "conflicting key value violates exclusion constraint" in err_msg and "patient" in err_msg:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "PATIENT_SLOT_CONFLICT",
                    "message": "You already have another active appointment scheduled during this requested time window.",
                },
            )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "code": "DOCTOR_SLOT_UNAVAILABLE",
                "message": "The selected new slot was just booked by another patient.",
            },
        )
    except Exception:
        await db.rollback()
        raise
