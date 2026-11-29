"""
backend/app/services/appointment_slot_discovery.py
Doctor OPD Slot Discovery Service (APPT-003).

Generates real-time bookable time slots for a specific physician on a given local
hospital date by combining:
  1. Physician active status (`hospital.doctors` JOIN `auth.users`).
  2. Configured weekly OPD schedules (`hospital.doctor_availability`) respecting
     `effective_start_date`, `effective_end_date`, and `slot_duration_minutes`.
  3. Existing booked appointments (`hospital.appointments` where `status = 'scheduled'`).
  4. Hospital timezone (`Asia/Kolkata` default), past-slot cutoff, and 90-day booking horizon.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.services.appointment_service import (
    MAX_BOOKING_HORIZON_DAYS,
    get_hospital_timezone,
)


async def get_doctor_available_slots(
    db: AsyncSession,
    doctor_id: UUID,
    target_date: date,
) -> Dict[str, Any]:
    """
    Returns all configured OPD slots for `doctor_id` on `target_date` (hospital local date),
    marking each slot as available or unavailable (already booked or in the past).
    """
    hospital_tz = get_hospital_timezone()
    now_utc = datetime.now(timezone.utc)
    today_local = now_utc.astimezone(hospital_tz).date()

    if target_date < today_local:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "PAST_DATE_NOT_ALLOWED",
                "message": "Cannot query appointment availability for a past date.",
            },
        )

    max_date = today_local + timedelta(days=MAX_BOOKING_HORIZON_DAYS)
    if target_date > max_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "BOOKING_HORIZON_EXCEEDED",
                "message": f"Appointment slots can only be viewed up to {MAX_BOOKING_HORIZON_DAYS} days in advance.",
            },
        )

    # 1. Verify doctor exists and is active
    doc_res = await db.execute(
        text(
            """
            SELECT d.id, d.specialization, u.first_name, u.last_name, u.is_active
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
            detail={
                "code": "DOCTOR_NOT_FOUND",
                "message": "Selected physician does not exist.",
            },
        )
    if doc_row["is_active"] is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "DOCTOR_INACTIVE",
                "message": "Selected physician is currently inactive.",
            },
        )

    doctor_name = f"Dr. {doc_row['first_name']} {doc_row['last_name']}".strip()

    # 2. Fetch configured weekly schedules for this day of week (0=Sun..6=Sat)
    dow = (target_date.weekday() + 1) % 7
    avail_res = await db.execute(
        text(
            """
            SELECT DISTINCT start_time, end_time, slot_duration_minutes,
                   effective_start_date, effective_end_date
            FROM hospital.doctor_availability
            WHERE doctor_id = :did
              AND day_of_week = :dow
              AND is_active = TRUE
            ORDER BY start_time ASC
            """
        ),
        {"did": doctor_id, "dow": dow},
    )
    avails = [
        row
        for row in avail_res.mappings().all()
        if (not row["effective_start_date"] or target_date >= row["effective_start_date"])
        and (not row["effective_end_date"] or target_date <= row["effective_end_date"])
    ]

    if not avails:
        return {
            "doctor_id": str(doctor_id),
            "doctor_name": doctor_name,
            "specialization": doc_row["specialization"],
            "date": target_date.isoformat(),
            "timezone": str(hospital_tz),
            "total_slots": 0,
            "available_count": 0,
            "slots": [],
        }

    # 3. Fetch active booked appointments overlapping this local day
    day_start_local = datetime(target_date.year, target_date.month, target_date.day, 0, 0, 0, tzinfo=hospital_tz)
    day_end_local = day_start_local + timedelta(days=1)
    day_start_utc = day_start_local.astimezone(timezone.utc)
    day_end_utc = day_end_local.astimezone(timezone.utc)

    booked_res = await db.execute(
        text(
            """
            SELECT scheduled_at, scheduled_end_at
            FROM hospital.appointments
            WHERE doctor_id = :did
              AND status = 'scheduled'
              AND scheduled_at < :day_end
              AND scheduled_end_at > :day_start
            """
        ),
        {"did": doctor_id, "day_start": day_start_utc, "day_end": day_end_utc},
    )
    booked_intervals = [
        (row["scheduled_at"], row["scheduled_end_at"])
        for row in booked_res.mappings().all()
        if row["scheduled_at"] is not None and row["scheduled_end_at"] is not None
    ]

    # 4. Expand windows into slot boundaries and check availability
    slots: List[Dict[str, Any]] = []
    seen_starts: set[datetime] = set()

    for avail in avails:
        duration = int(avail["slot_duration_minutes"] or 20)
        start_t = avail["start_time"]
        end_t = avail["end_time"]

        cursor_local = datetime(
            target_date.year,
            target_date.month,
            target_date.day,
            start_t.hour,
            start_t.minute,
            start_t.second,
            tzinfo=hospital_tz,
        )
        window_end_local = datetime(
            target_date.year,
            target_date.month,
            target_date.day,
            end_t.hour,
            end_t.minute,
            end_t.second,
            tzinfo=hospital_tz,
        )

        while cursor_local + timedelta(minutes=duration) <= window_end_local:
            slot_end_local = cursor_local + timedelta(minutes=duration)
            slot_start_utc = cursor_local.astimezone(timezone.utc)
            slot_end_utc = slot_end_local.astimezone(timezone.utc)

            if slot_start_utc not in seen_starts:
                seen_starts.add(slot_start_utc)
                is_past = slot_start_utc <= now_utc
                is_booked = any(
                    b_start < slot_end_utc and b_end > slot_start_utc
                    for b_start, b_end in booked_intervals
                )
                is_available = (not is_past) and (not is_booked)
                slots.append(
                    {
                        "start_at_utc": slot_start_utc.isoformat(),
                        "end_at_utc": slot_end_utc.isoformat(),
                        "start_local": cursor_local.strftime("%H:%M"),
                        "end_local": slot_end_local.strftime("%H:%M"),
                        "duration_minutes": duration,
                        "is_available": is_available,
                        "unavailable_reason": (
                            "PAST" if is_past else ("BOOKED" if is_booked else None)
                        ),
                    }
                )

            cursor_local = slot_end_local

    slots.sort(key=lambda s: s["start_at_utc"])
    available_count = sum(1 for s in slots if s["is_available"])

    return {
        "doctor_id": str(doctor_id),
        "doctor_name": doctor_name,
        "specialization": doc_row["specialization"],
        "date": target_date.isoformat(),
        "timezone": str(hospital_tz),
        "total_slots": len(slots),
        "available_count": available_count,
        "slots": slots,
    }
