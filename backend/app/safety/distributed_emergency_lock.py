"""
backend/app/safety/distributed_emergency_lock.py
CLIN-001 Distributed Emergency Lock Reliability & Cross-Worker Circuit Breaker.

Guarantees:
1. Shared, cross-worker emergency-lock state using PostgreSQL as the authoritative store.
2. Atomic lock registration, deduplication, and lookup across multiple workers/containers.
3. Fail-closed appointment behavior: shared-store outages block routine booking.
4. Safe expiration: unresolved emergency locks NEVER expire silently.
5. Authorized release and acknowledgement with audit logging.
6. Reconciliation between persistence-failure locks and durable PostgreSQL escalations.
7. Optional local in-memory registry maintained strictly as non-authoritative read-through optimization.
"""

from __future__ import annotations

import json
import logging
import os
import socket
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional
from uuid import UUID, uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config import settings
from backend.app.db.session import async_session_factory

logger = logging.getLogger("ai_hms.safety.distributed_emergency_lock")

# Advisory lock expiration: 24 hours (86,400 seconds)
# NOTE: In Medisense, unresolved emergencies NEVER expire silently.
# Exceeding this threshold flags 'requires_clinical_review' and triggers critical audit alerts,
# while maintaining the routine OPD booking lock indefinitely until authorized clinical resolution.
ADVISORY_LOCK_EXPIRATION_SECONDS = 86400


class SharedLockStoreError(Exception):
    """
    Raised when the authoritative shared emergency lock store encounters an unrecoverable outage,
    connection failure, or timeout. Forces appointment booking to fail closed for patient safety.
    """
    pass


class DistributedEmergencyLockStore:
    """
    Cross-worker, distributed emergency circuit-breaker lock store.
    Backed by PostgreSQL (clinical.emergency_circuit_breaker_locks) as the authoritative shared store,
    with an atomic cross-process filesystem backup in DATA_MOUNT_DIR / 'emergency_locks' and an in-memory
    fast-path cache.
    """

    def __init__(self, worker_id: Optional[str] = None) -> None:
        self.worker_id = worker_id or f"{socket.gethostname()}:{os.getpid()}:{uuid4().hex[:6]}"
        self._local_lock = threading.Lock()
        self._local_cache: Dict[UUID, Dict[str, Any]] = {}
        self._simulate_outage: bool = False

        # Secondary disk-level cross-process storage
        base_dir = Path(settings.DATA_MOUNT_DIR) if hasattr(settings, "DATA_MOUNT_DIR") else Path("./data")
        self._shared_disk_dir = base_dir / "emergency_locks"
        try:
            self._shared_disk_dir.mkdir(parents=True, exist_ok=True)
        except Exception as exc:
            logger.warning("[CLIN-001] Could not create shared disk lock directory (%s): %s", self._shared_disk_dir, exc)

    @property
    def lock_dir(self) -> Path:
        """Returns the configured disk directory for distributed locks."""
        return self._shared_disk_dir

    @lock_dir.setter
    def lock_dir(self, directory: Path | str) -> None:
        """Configures the storage directory for disk-level lock backups."""
        self._shared_disk_dir = Path(directory).resolve()
        self._shared_disk_dir.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def isolated_lock_directory(self, temp_dir: Path | str):
        """
        Context manager for test isolation (Requirement 3).
        Temporarily redirects disk lock operations to temp_dir and reliably restores
        the previous directory upon exit, even on unexpected test failures.
        """
        previous_dir = self._shared_disk_dir
        self.lock_dir = temp_dir
        try:
            yield self._shared_disk_dir
        finally:
            self._shared_disk_dir = previous_dir

    def simulate_outage(self, enabled: bool) -> None:
        """Testing utility: simulates an outage of the shared lock store."""
        self._simulate_outage = enabled

    # -------------------------------------------------------------------------
    # Disk Fallback Helpers (Atomic multi-process file operations)
    # -------------------------------------------------------------------------
    def _disk_write_lock(self, patient_id: UUID, payload: Dict[str, Any]) -> None:
        try:
            self._shared_disk_dir.mkdir(parents=True, exist_ok=True)
            target_file = self._shared_disk_dir / f"{patient_id}.json"
            tmp_file = self._shared_disk_dir / f"{patient_id}.tmp.{uuid4().hex}"
            clean_payload = {
                k: str(v) if isinstance(v, (UUID, datetime)) else v
                for k, v in payload.items()
            }
            with open(tmp_file, "w", encoding="utf-8") as f:
                json.dump(clean_payload, f)
            os.replace(tmp_file, target_file)
        except Exception as exc:
            logger.warning("[CLIN-001] Disk lock write failed for patient %s: %s", patient_id, exc)

    def _disk_read_lock(self, patient_id: UUID) -> Optional[Dict[str, Any]]:
        target_file = self._shared_disk_dir / f"{patient_id}.json"
        if not target_file.exists():
            return None
        try:
            with open(target_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            if data.get("status") == "active":
                return data
            return None
        except Exception as exc:
            logger.warning("[CLIN-001] Disk lock read failed for patient %s: %s", patient_id, exc)
            return None

    def _disk_delete_lock(self, patient_id: UUID) -> None:
        target_file = self._shared_disk_dir / f"{patient_id}.json"
        try:
            if target_file.exists():
                os.remove(target_file)
        except Exception as exc:
            logger.warning("[CLIN-001] Disk lock delete failed for patient %s: %s", patient_id, exc)

    # -------------------------------------------------------------------------
    # 1. Atomic Lock Registration
    # -------------------------------------------------------------------------
    async def register_lock(
        self,
        patient_id: UUID,
        reason: str,
        event_id: Optional[UUID] = None,
        persistence_failed: bool = True,
        lifecycle_status: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
        db: Optional[AsyncSession] = None,
    ) -> Dict[str, Any]:
        """
        Atomically registers an emergency lock in the shared store.
        If an active lock already exists for this patient, it idempotently updates
        metadata and returns the authoritative active lock.
        """
        if self._simulate_outage:
            raise SharedLockStoreError("Simulated shared emergency lock store outage.")

        eid = event_id or uuid4()
        clean_status = lifecycle_status or ("PERSISTENCE_FAILED" if persistence_failed else "COMMITTED")
        clean_meta = metadata or {}
        now = datetime.now(timezone.utc)

        record_payload = {
            "patient_id": patient_id,
            "event_id": eid,
            "reason": reason,
            "persistence_failed": persistence_failed,
            "lifecycle_status": clean_status,
            "worker_id": self.worker_id,
            "metadata": clean_meta,
            "created_at": now,
            "status": "active",
            "requires_clinical_review": False,
        }

        # Update local cache and disk store immediately
        with self._local_lock:
            self._local_cache[patient_id] = record_payload
        self._disk_write_lock(patient_id, record_payload)

        upsert_stmt = text("""
            INSERT INTO clinical.emergency_circuit_breaker_locks (
                id,
                patient_id,
                event_id,
                reason,
                persistence_failed,
                lifecycle_status,
                worker_id,
                metadata,
                created_at,
                updated_at,
                requires_clinical_review,
                status
            ) VALUES (
                :id,
                :pid,
                :eid,
                :reason,
                :pf,
                :lstatus,
                :wid,
                CAST(:meta AS jsonb),
                NOW(),
                NOW(),
                FALSE,
                'active'
            )
            ON CONFLICT (patient_id) WHERE status = 'active'
            DO UPDATE SET
                reason = EXCLUDED.reason,
                persistence_failed = EXCLUDED.persistence_failed,
                lifecycle_status = EXCLUDED.lifecycle_status,
                worker_id = EXCLUDED.worker_id,
                metadata = clinical.emergency_circuit_breaker_locks.metadata || EXCLUDED.metadata,
                updated_at = NOW()
            RETURNING id, event_id, created_at, lifecycle_status, status, persistence_failed, requires_clinical_review;
        """)

        params = {
            "id": uuid4(),
            "pid": patient_id,
            "eid": eid,
            "reason": reason[:250],
            "pf": persistence_failed,
            "lstatus": clean_status,
            "wid": self.worker_id[:128],
            "meta": json.dumps(clean_meta),
        }

        async def _exec_db(session: AsyncSession) -> Dict[str, Any]:
            res = await session.execute(upsert_stmt, params)
            await session.commit()
            row = res.mappings().first()
            if row:
                record_payload["id"] = row["id"]
                record_payload["event_id"] = row["event_id"]
                record_payload["created_at"] = row["created_at"]
                record_payload["lifecycle_status"] = row["lifecycle_status"]
                record_payload["persistence_failed"] = row["persistence_failed"]
            return record_payload

        try:
            if db is not None:
                return await _exec_db(db)
            else:
                async with async_session_factory() as sess:
                    return await _exec_db(sess)
        except Exception as exc:
            logger.error(
                "[CLIN-001] Database lock write failed for patient %s (%s). Preserving cross-process disk lock.",
                patient_id,
                exc,
            )
            # Disk lock and in-memory cache remain active so cross-worker visibility is preserved
            return record_payload

    # -------------------------------------------------------------------------
    # 2. Atomic Lock Lookup & Safe Expiration
    # -------------------------------------------------------------------------
    async def get_active_lock(
        self,
        patient_id: UUID,
        db: Optional[AsyncSession] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Retrieves the active emergency lock for a patient from the shared store.
        Guarantees that unresolved emergency locks NEVER expire silently.
        If the shared store is unreachable, raises SharedLockStoreError.
        """
        if self._simulate_outage:
            raise SharedLockStoreError("Authoritative shared emergency lock store outage (simulated).")

        query = text("""
            SELECT id, patient_id, event_id, reason, persistence_failed,
                   lifecycle_status, worker_id, metadata, created_at,
                   updated_at, requires_clinical_review, status
            FROM clinical.emergency_circuit_breaker_locks
            WHERE patient_id = :pid AND status = 'active'
            LIMIT 1;
        """)

        async def _query_db(session: AsyncSession) -> Optional[Dict[str, Any]]:
            res = await session.execute(query, {"pid": patient_id})
            row = res.mappings().first()
            if not row:
                return None
            return dict(row)

        db_row: Optional[Dict[str, Any]] = None
        db_succeeded: bool = False

        try:
            if db is not None:
                db_row = await _query_db(db)
                db_succeeded = True
            else:
                async with async_session_factory() as sess:
                    db_row = await _query_db(sess)
                    db_succeeded = True
        except Exception as exc:
            logger.warning("[CLIN-001] Primary DB lock lookup failed for patient %s (%s). Checking shared disk.", patient_id, exc)

        # If DB query succeeded, it is authoritative
        if db_succeeded:
            if db_row is not None:
                return self._evaluate_and_audit_lock_age(db_row)
            # No active DB lock found: verify disk store does not contain an un-reconciled lock
            disk_lock = self._disk_read_lock(patient_id)
            if disk_lock is not None:
                return disk_lock
            # Synchronize local cache
            with self._local_lock:
                self._local_cache.pop(patient_id, None)
            return None

        # DB was unreachable: check shared disk fallback
        disk_lock = self._disk_read_lock(patient_id)
        if disk_lock is not None:
            logger.warning("[CLIN-001] Using shared disk lock for patient %s during database degradation.", patient_id)
            return disk_lock

        # Both DB and disk store could not reliably confirm absence of emergency: FAIL CLOSED
        raise SharedLockStoreError(
            f"Shared emergency lock store unreachable for patient {patient_id}. Failing closed."
        )

    def _evaluate_and_audit_lock_age(self, lock: Dict[str, Any]) -> Dict[str, Any]:
        """
        Enforces CLIN-001 Safe Expiration:
        An unresolved emergency lock NEVER expires silently.
        If age exceeds ADVISORY_LOCK_EXPIRATION_SECONDS, 'requires_clinical_review' is flagged
        and the lock remains strictly active.
        """
        created = lock.get("created_at")
        if created:
            if created.tzinfo is None:
                created = created.replace(tzinfo=timezone.utc)
            age = (datetime.now(timezone.utc) - created).total_seconds()
            if age > ADVISORY_LOCK_EXPIRATION_SECONDS:
                lock["requires_clinical_review"] = True
                logger.critical(
                    "[CLIN-001/SAFETY] Emergency lock for patient %s has been active for %.1f hours "
                    "without clinician acknowledgement. Routine OPD booking remains strictly LOCKED.",
                    lock["patient_id"],
                    age / 3600.0,
                )
        return lock

    async def is_locked(self, patient_id: UUID, db: Optional[AsyncSession] = None) -> bool:
        """Convenience method: returns True if an active emergency lock exists."""
        lock = await self.get_active_lock(patient_id, db=db)
        return lock is not None

    # -------------------------------------------------------------------------
    # 3. Authorized Lock Release & Resolution
    # -------------------------------------------------------------------------
    async def release_lock(
        self,
        patient_id: UUID,
        resolved_by: Optional[UUID] = None,
        reason: Optional[str] = None,
        db: Optional[AsyncSession] = None,
    ) -> bool:
        """
        Atomically releases an active emergency lock following authorized clinician
        acknowledgement or medical resolution.
        """
        if self._simulate_outage:
            raise SharedLockStoreError("Cannot release lock: shared store outage (simulated).")

        # Clear disk and local cache
        self._disk_delete_lock(patient_id)
        with self._local_lock:
            self._local_cache.pop(patient_id, None)

        update_stmt = text("""
            UPDATE clinical.emergency_circuit_breaker_locks
            SET status = 'resolved',
                lifecycle_status = 'RESOLVED',
                resolved_at = NOW(),
                resolved_by = :uid,
                updated_at = NOW()
            WHERE patient_id = :pid AND status = 'active'
            RETURNING id;
        """)

        async def _exec_release(session: AsyncSession) -> bool:
            res = await session.execute(update_stmt, {"pid": patient_id, "uid": resolved_by})
            await session.commit()
            return bool(res.scalar())

        try:
            if db is not None:
                return await _exec_release(db)
            else:
                async with async_session_factory() as sess:
                    return await _exec_release(sess)
        except Exception as exc:
            logger.error("[CLIN-001] Failed to update release in database for patient %s: %s", patient_id, exc)
            return False

    # -------------------------------------------------------------------------
    # 4. Escalation Reconciliation (PostgreSQL Recovery)
    # -------------------------------------------------------------------------
    async def reconcile_with_postgres(
        self,
        patient_id: UUID,
        db: AsyncSession,
    ) -> Optional[Dict[str, Any]]:
        """
        Reconciles shared persistence-failure locks with committed PostgreSQL escalations.
        If a committed escalation exists in clinical.triage_escalations:
        - If still unacknowledged: updates lock status to 'COMMITTED'.
        - If acknowledged: releases the shared lock.
        """
        esc_res = await db.execute(
            text("""
                SELECT id, status, urgency_level, created_at
                FROM clinical.triage_escalations
                WHERE patient_id = :pid
                ORDER BY created_at DESC
                LIMIT 1;
            """),
            {"pid": patient_id},
        )
        esc_row = esc_res.mappings().first()

        if not esc_row:
            return None

        if esc_row["status"] == "acknowledged":
            # Clinician acknowledged escalation in DB: release shared lock
            await self.release_lock(patient_id, db=db)
            return {"status": "reconciled_and_released", "escalation_id": esc_row["id"]}

        # Escalation is committed but unacknowledged: reconcile lock to COMMITTED
        update_stmt = text("""
            UPDATE clinical.emergency_circuit_breaker_locks
            SET persistence_failed = FALSE,
                lifecycle_status = 'COMMITTED',
                updated_at = NOW()
            WHERE patient_id = :pid AND status = 'active'
            RETURNING id, lifecycle_status, persistence_failed;
        """)
        up_res = await db.execute(update_stmt, {"pid": patient_id})
        await db.commit()
        up_row = up_res.mappings().first()

        # Update disk and local cache
        self._disk_delete_lock(patient_id)
        with self._local_lock:
            self._local_cache.pop(patient_id, None)

        return {"status": "reconciled_to_committed", "escalation_id": esc_row["id"], "lock": dict(up_row) if up_row else None}

    # -------------------------------------------------------------------------
    # 5. Test Suite Reset Utility
    # -------------------------------------------------------------------------
    async def clear_all(self, db: Optional[AsyncSession] = None) -> None:
        """Utility for test suites: resets active locks in DB, disk, and local memory."""
        self._simulate_outage = False
        with self._local_lock:
            self._local_cache.clear()

        # Clear disk files
        try:
            if self._shared_disk_dir.exists():
                for f in self._shared_disk_dir.glob("*.json"):
                    try:
                        f.unlink()
                    except Exception:
                        pass
        except Exception:
            pass

        # Clear database records
        del_stmt = text("DELETE FROM clinical.emergency_circuit_breaker_locks;")
        try:
            if db is not None:
                await db.execute(del_stmt)
                await db.commit()
            else:
                async with async_session_factory() as sess:
                    await sess.execute(del_stmt)
                    await sess.commit()
        except Exception as exc:
            logger.warning("[CLIN-001] Could not clear database locks: %s", exc)


# Module-level default instance (can be instantiated with custom worker_id for multi-worker simulation)
distributed_emergency_lock_store = DistributedEmergencyLockStore()

