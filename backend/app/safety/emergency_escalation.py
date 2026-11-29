"""
backend/app/safety/emergency_escalation.py
CLIN-001 Hardened Emergency Escalation Persistence and Failure Safety.

Guarantees:
1. Durable transactional persistence before reporting successful escalation.
2. Explicit distinction between:
   - EMERGENCY_DETECTED_AND_PERSISTED
   - EMERGENCY_DETECTED_PERSISTENCE_FAILED
   - NO_EMERGENCY
3. Stable idempotency and duplicate prevention using PostgreSQL partial unique constraints.
4. Fail-closed emergency circuit-breaker: blocks routine OPD booking even if database persistence fails.
5. Notification and dispatch reliability: no premature claims of clinician notification or ambulance dispatch.
"""

from __future__ import annotations

import hashlib
import logging
import threading
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Tuple
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.session import async_session_factory

logger = logging.getLogger("ai_hms.safety.emergency_escalation")


# ============================================================================
# 1. In-Memory Fail-Closed Emergency Circuit-Breaker Registry
# ============================================================================

class EmergencyCircuitBreakerRegistry:
    """
    Thread-safe in-memory registry of active emergency patient locks.
    Guarantees that if database persistence fails during emergency triage intake,
    the patient is STILL fail-closed locked from routine OPD booking.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._registry: Dict[UUID, Dict[str, Any]] = {}

    def register_lock(
        self,
        patient_id: UUID,
        reason: str,
        escalation_id: Optional[UUID] = None,
        persistence_failed: bool = False,
    ) -> None:
        with self._lock:
            self._registry[patient_id] = {
                "patient_id": patient_id,
                "reason": reason,
                "escalation_id": escalation_id,
                "persistence_failed": persistence_failed,
                "lifecycle_status": "PERSISTENCE_FAILED" if persistence_failed else "COMMITTED",
                "locked_at": datetime.now(timezone.utc),
            }
            logger.warning(
                "[CLIN-001] Emergency circuit-breaker locked for patient %s (persistence_failed=%s, reason=%s)",
                patient_id,
                persistence_failed,
                reason,
            )

    def is_locked(self, patient_id: UUID) -> bool:
        with self._lock:
            entry = self._registry.get(patient_id)
            if not entry:
                return False
            # CLIN-001 Safe Expiration: An unresolved emergency lock NEVER expires silently.
            # If age exceeds 24 hours, flag requires_clinical_review and retain lock indefinitely.
            age_seconds = (datetime.now(timezone.utc) - entry["locked_at"]).total_seconds()
            if age_seconds > 86400:
                entry["requires_clinical_review"] = True
                logger.critical(
                    "[CLIN-001/SAFETY] Emergency lock for patient %s has exceeded 24 hours without clinical resolution. Retaining lock (fail-closed).",
                    patient_id,
                )
            return True

    def get_lock(self, patient_id: UUID) -> Optional[Dict[str, Any]]:
        with self._lock:
            return self._registry.get(patient_id)

    def release_lock(self, patient_id: UUID) -> None:
        with self._lock:
            if patient_id in self._registry:
                del self._registry[patient_id]
                logger.info("[CLIN-001] Emergency circuit-breaker released for patient %s", patient_id)

    def clear_all(self) -> None:
        """Utility for test suite cleanup."""
        with self._lock:
            self._registry.clear()


emergency_circuit_breaker_registry = EmergencyCircuitBreakerRegistry()


# ============================================================================
# 2. Durable Escalation Persistence Engine (Transactional & Idempotent)
# ============================================================================

async def persist_emergency_escalation(
    patient_id: UUID,
    triggered_by_rule: str,
    db: Optional[AsyncSession] = None,
    chat_session_id: Optional[UUID] = None,
    client_idempotency_key: Optional[str] = None,
) -> Tuple[bool, Optional[UUID], str, Optional[str]]:
    """
    Persists an emergency escalation record into `clinical.triage_escalations`
    with strict transactional guarantees and duplicate prevention.

    Returns:
        (persisted: bool, escalation_id: Optional[UUID], lifecycle_status: str, error_message: Optional[str])

    Lifecycle statuses:
        - "COMMITTED": Transaction committed successfully to database.
        - "PERSISTENCE_FAILED": Database write or commit failed; fail-closed safety active.
    """
    if not patient_id:
        return False, None, "PERSISTENCE_FAILED", "MISSING_PATIENT_ID"

    # Truncate rule description to schema limits without leaking PHI
    clean_rule = (triggered_by_rule or "EMERGENCY_RED_FLAG").strip()
    if len(clean_rule) > 150:
        clean_rule = clean_rule[:147] + "..."

    # Compute stable event hash and lifecycle-scoped idempotency key
    event_str = f"{patient_id}:{clean_rule}:{chat_session_id or 'none'}"
    event_hash = hashlib.sha256(event_str.encode("utf-8")).hexdigest()[:64]
    if client_idempotency_key and str(client_idempotency_key).strip():
        raw_idem = str(client_idempotency_key).strip()
        prefix = f"triage:{patient_id}:"
        idempotency_key = raw_idem if raw_idem.startswith(prefix) else f"{prefix}{raw_idem}"
    else:
        idempotency_key = f"triage:{patient_id}:{clean_rule}"
    if len(idempotency_key) > 128:
        idempotency_key = idempotency_key[:128]

    # Check if a chat_session_id is valid in ai.chat_sessions to prevent foreign key errors
    valid_chat_session_id: Optional[UUID] = None

    async def _execute_upsert(session: AsyncSession) -> Optional[UUID]:
        nonlocal valid_chat_session_id
        if chat_session_id is not None and valid_chat_session_id is None:
            chk = await session.execute(
                text("SELECT id FROM ai.chat_sessions WHERE id = :csid LIMIT 1"),
                {"csid": chat_session_id},
            )
            if chk.scalar() is not None:
                valid_chat_session_id = chat_session_id

        # If caller supplied an explicit client_idempotency_key that matches an active unacknowledged row, return it
        if client_idempotency_key:
            existing_idem = await session.execute(
                text(
                    """
                    SELECT id FROM clinical.triage_escalations
                    WHERE patient_id = :pid
                      AND idempotency_key = :idem_key
                      AND status = 'unacknowledged'
                    LIMIT 1
                    """
                ),
                {"pid": patient_id, "idem_key": idempotency_key},
            )
            existing_id = existing_idem.scalar()
            if existing_id is not None:
                return existing_id

        escalation_id = uuid4()
        now = datetime.now(timezone.utc)

        # Idempotent insert with ON CONFLICT resolution on active ('unacknowledged') escalations
        upsert_q = text("""
            INSERT INTO clinical.triage_escalations (
                id,
                patient_id,
                chat_session_id,
                triggered_by_rule,
                urgency_level,
                status,
                idempotency_key,
                event_hash,
                created_at
            ) VALUES (
                :id,
                :pid,
                :csid,
                :rule,
                'EMERGENCY',
                'unacknowledged',
                :idem_key,
                :ev_hash,
                :now
            )
            ON CONFLICT (patient_id, triggered_by_rule) WHERE status = 'unacknowledged'
            DO UPDATE SET
                chat_session_id = COALESCE(EXCLUDED.chat_session_id, clinical.triage_escalations.chat_session_id)
            RETURNING id;
        """)

        res = await session.execute(upsert_q, {
            "id": escalation_id,
            "pid": patient_id,
            "csid": valid_chat_session_id,
            "rule": clean_rule,
            "idem_key": idempotency_key,
            "ev_hash": event_hash,
            "now": now,
        })
        await session.commit()
        row = res.fetchone()
        return row[0] if row else None

    from backend.app.safety.distributed_emergency_lock import distributed_emergency_lock_store

    last_error: Optional[str] = None
    # Attempt 1: Using provided caller session
    if db is not None:
        try:
            persisted_id = await _execute_upsert(db)
            if persisted_id:
                emergency_circuit_breaker_registry.register_lock(
                    patient_id=patient_id,
                    reason=clean_rule,
                    escalation_id=persisted_id,
                    persistence_failed=False,
                )
                try:
                    await distributed_emergency_lock_store.register_lock(
                        patient_id=patient_id,
                        reason=clean_rule,
                        event_id=persisted_id,
                        persistence_failed=False,
                        lifecycle_status="COMMITTED",
                        db=db,
                    )
                except Exception as d_exc:
                    logger.warning("[CLIN-001] Distributed lock registration warning: %s", d_exc)
                logger.info(
                    "[CLIN-001] Emergency escalation committed successfully: id=%s, patient=%s, rule=%s",
                    persisted_id,
                    patient_id,
                    clean_rule,
                )
                return True, persisted_id, "COMMITTED", None
        except Exception as exc:
            last_error = str(exc) or type(exc).__name__
            logger.error(
                "[CLIN-001] Primary session escalation write failed (%s); attempting isolated fallback session.",
                type(exc).__name__,
            )
            try:
                await db.rollback()
            except Exception:
                pass

    # Attempt 2: Isolated fallback session
    try:
        async with async_session_factory() as fallback_session:
            persisted_id = await _execute_upsert(fallback_session)
            if persisted_id:
                emergency_circuit_breaker_registry.register_lock(
                    patient_id=patient_id,
                    reason=clean_rule,
                    escalation_id=persisted_id,
                    persistence_failed=False,
                )
                try:
                    await distributed_emergency_lock_store.register_lock(
                        patient_id=patient_id,
                        reason=clean_rule,
                        event_id=persisted_id,
                        persistence_failed=False,
                        lifecycle_status="COMMITTED",
                        db=fallback_session,
                    )
                except Exception as d_exc:
                    logger.warning("[CLIN-001] Distributed lock registration warning: %s", d_exc)
                logger.info(
                    "[CLIN-001] Fallback escalation committed successfully: id=%s, patient=%s",
                    persisted_id,
                    patient_id,
                )
                return True, persisted_id, "COMMITTED", None
    except Exception as exc:
        last_error = str(exc) or type(exc).__name__
        logger.critical(
            "[CLIN-001] All database attempts to persist emergency escalation failed for patient %s: %s",
            patient_id,
            type(exc).__name__,
        )

    # Database persistence failed: activate fail-closed in-memory and distributed lock
    emergency_circuit_breaker_registry.register_lock(
        patient_id=patient_id,
        reason=clean_rule,
        escalation_id=None,
        persistence_failed=True,
    )
    try:
        await distributed_emergency_lock_store.register_lock(
            patient_id=patient_id,
            reason=clean_rule,
            event_id=uuid4(),
            persistence_failed=True,
            lifecycle_status="PERSISTENCE_FAILED",
            db=None,
        )
    except Exception as d_exc:
        logger.warning("[CLIN-001] Distributed emergency lock store write warning: %s", d_exc)

    return False, None, "PERSISTENCE_FAILED", last_error or "DATABASE_PERSISTENCE_FAILED"

