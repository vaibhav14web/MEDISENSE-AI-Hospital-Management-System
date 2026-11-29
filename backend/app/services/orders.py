"""
backend/app/services/orders.py
Service layer for Computerized Physician Order Entry (CPOE) and Nursing Task Interoperability.
Enforces strict state transitions, care-scope boundaries, single-transaction fulfillment,
and immutable clinical security audit logging.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set
from uuid import UUID, uuid4

from fastapi import HTTPException, status
from sqlalchemy import func, text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.models.ai import ClinicalSecurityAuditLog
from backend.app.db.models.clinical import PhysicianOrder
from backend.app.schemas.orders import (
    ORDER_CODE_CATALOG,
    PhysicianOrderCreateRequest,
    PhysicianOrderDiscontinueRequest,
    PhysicianOrderFulfillRequest,
    PhysicianOrderQueueResponse,
    PhysicianOrderResponse,
)

logger = logging.getLogger("medisense.orders")

# Aliases for LOINC and standard clinical biomarkers
LAB_CODE_ALIASES: Dict[str, Set[str]] = {
    "PLT": {"PLT", "777-3"},
    "777-3": {"PLT", "777-3"},
    "ALT": {"ALT", "1742-6"},
    "1742-6": {"ALT", "1742-6"},
    "AST": {"AST", "1920-8"},
    "1920-8": {"AST", "1920-8"},
    "TBIL": {"TBIL", "1975-2"},
    "1975-2": {"TBIL", "1975-2"},
    "CREAT": {"CREAT", "2160-0"},
    "2160-0": {"CREAT", "2160-0"},
}

IMAGING_CODE_ALIASES: Dict[str, Set[str]] = {
    "CR": {"CR", "CHEST_XRAY", "XRAY_CHEST_2D", "CXR"},
    "CHEST_XRAY": {"CR", "CHEST_XRAY", "XRAY_CHEST_2D", "CXR"},
    "XRAY_CHEST_2D": {"CR", "CHEST_XRAY", "XRAY_CHEST_2D", "CXR"},
    "CXR": {"CR", "CHEST_XRAY", "XRAY_CHEST_2D", "CXR"},
}


async def log_order_audit(
    actor_id: UUID,
    actor_role: str,
    patient_id: UUID,
    action_category: str,
    order_id: UUID,
    justification: str,
    ip_address: Optional[str],
    db: AsyncSession,
) -> None:
    """
    Appends an immutable clinical security audit log record to ai.clinical_security_audit_logs.
    Database triggers strictly prevent UPDATE or DELETE on this audit table.
    """
    try:
        audit_entry = ClinicalSecurityAuditLog(
            actor_user_id=actor_id,
            actor_role=actor_role,
            patient_id=patient_id,
            action_category=action_category,
            resource_table="clinical.physician_orders",
            resource_id=order_id,
            justification=justification[:500] if justification else "CPOE_ACTION",
            ip_address=ip_address,
        )
        db.add(audit_entry)
        await db.flush()
    except Exception as exc:
        logger.error("[CPOE_AUDIT_ERROR] Failed to persist audit log entry: %s", exc)
        # Re-raise so the enclosing transaction aborts (fail closed)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="AUDIT_PERSISTENCE_FAILURE: Could not securely log CPOE action to audit trail.",
        )


async def log_order_audit_isolated(
    actor_id: UUID,
    actor_role: str,
    patient_id: UUID,
    action_category: str,
    order_id: UUID,
    justification: str,
    ip_address: Optional[str],
) -> None:
    """
    Persists an immutable audit log record in an isolated database session.
    Ensures that security rejections and violations remain committed even when
    the main transactional operation aborts / rolls back.
    """
    from backend.app.db.session import async_session_factory
    try:
        async with async_session_factory() as audit_db:
            audit_entry = ClinicalSecurityAuditLog(
                actor_user_id=actor_id,
                actor_role=actor_role,
                patient_id=patient_id,
                action_category=action_category,
                resource_table="clinical.physician_orders",
                resource_id=order_id,
                justification=justification[:500] if justification else "CPOE_ACTION",
                ip_address=ip_address,
            )
            audit_db.add(audit_entry)
            await audit_db.commit()
    except Exception as exc:
        logger.error("[CPOE_AUDIT_ISOLATED_ERROR] Failed to persist isolated audit entry: %s", exc)


async def create_physician_order(
    patient_id: UUID,
    doctor_id: UUID,
    doctor_user_id: UUID,
    payload: PhysicianOrderCreateRequest,
    ip_address: Optional[str],
    db: AsyncSession,
) -> Dict[str, Any]:
    """
    Creates a new structured physician order with PENDING state.
    Enforces per-doctor idempotency if idempotency_key is provided.
    """
    # 1. Check idempotency
    if payload.idempotency_key:
        stmt = text(
            """
            SELECT po.*, 
                   u_doc.first_name AS doc_first_name, u_doc.last_name AS doc_last_name,
                   u_pat.first_name AS pat_first_name, u_pat.last_name AS pat_last_name
            FROM clinical.physician_orders po
            JOIN hospital.doctors d ON d.id = po.doctor_id
            JOIN auth.users u_doc ON u_doc.id = d.user_id
            JOIN clinical.patients p ON p.id = po.patient_id
            JOIN auth.users u_pat ON u_pat.id = p.user_id
            WHERE po.doctor_id = :did AND po.idempotency_key = :ikey
            LIMIT 1
            """
        )
        existing_res = await db.execute(stmt, {"did": doctor_id, "ikey": payload.idempotency_key})
        existing = existing_res.mappings().first()
        if existing:
            logger.info("[CPOE] Idempotency match found for key %s (order %s)", payload.idempotency_key, existing["id"])
            return _format_order_dict(existing)

    # 2. Insert new order
    order_id = uuid4()
    insert_stmt = text(
        """
        INSERT INTO clinical.physician_orders (
            id, patient_id, doctor_id, order_type, order_code,
            order_title, clinical_instructions, urgency, status,
            idempotency_key, created_at, updated_at
        ) VALUES (
            :id, :pid, :did, :otype, :ocode,
            :otitle, :cinst, :urgency, 'PENDING',
            :ikey, NOW(), NOW()
        )
        RETURNING *
        """
    )
    insert_res = await db.execute(
        insert_stmt,
        {
            "id": order_id,
            "pid": patient_id,
            "did": doctor_id,
            "otype": payload.order_type.value,
            "ocode": payload.order_code.upper().strip(),
            "otitle": payload.order_title.strip(),
            "cinst": payload.clinical_instructions.strip() if payload.clinical_instructions else None,
            "urgency": payload.urgency.value,
            "ikey": payload.idempotency_key.strip() if payload.idempotency_key else None,
        },
    )
    new_order = insert_res.mappings().first()

    # 3. Write immutable audit log
    await log_order_audit(
        actor_id=doctor_user_id,
        actor_role="DOCTOR",
        patient_id=patient_id,
        action_category="ORDER_CREATE",
        order_id=order_id,
        justification=f"Physician order created: {payload.order_type.value} [{payload.order_code}] {payload.urgency.value}",
        ip_address=ip_address,
        db=db,
    )

    await db.commit()
    return await get_order_by_id_with_details(order_id, db)


async def get_patient_orders(
    patient_id: UUID,
    limit: int,
    offset: int,
    db: AsyncSession,
) -> List[Dict[str, Any]]:
    """
    Retrieves all physician orders for a specific patient, ordered by created_at DESC.
    Includes clinical metadata and closed-loop result associations.
    """
    safe_limit = max(1, min(limit, 100))
    safe_offset = max(0, offset)

    stmt = text(
        """
        SELECT po.*, 
               u_doc.first_name AS doc_first_name, u_doc.last_name AS doc_last_name,
               u_pat.first_name AS pat_first_name, u_pat.last_name AS pat_last_name,
               u_comp.first_name AS comp_first_name, u_comp.last_name AS comp_last_name
        FROM clinical.physician_orders po
        JOIN hospital.doctors d ON d.id = po.doctor_id
        JOIN auth.users u_doc ON u_doc.id = d.user_id
        JOIN clinical.patients p ON p.id = po.patient_id
        JOIN auth.users u_pat ON u_pat.id = p.user_id
        LEFT JOIN auth.users u_comp ON u_comp.id = po.completed_by
        WHERE po.patient_id = :pid
        ORDER BY po.created_at DESC
        LIMIT :limit OFFSET :offset
        """
    )
    res = await db.execute(stmt, {"pid": patient_id, "limit": safe_limit, "offset": safe_offset})
    rows = res.mappings().all()
    return [_format_order_dict(r) for r in rows]


async def get_nurse_orders_queue(
    nurse_user_id: UUID,
    limit: int,
    offset: int,
    db: AsyncSession,
) -> PhysicianOrderQueueResponse:
    """
    Authoritative Nurse Task Worklist.
    Returns pending and in-progress physician orders for patients currently assigned
    to the authenticated nurse within their active shift window.
    Strictly orders by: STAT (1) -> URGENT (2) -> ROUTINE (3), then created_at ASC.
    """
    safe_limit = max(1, min(limit, 100))
    safe_offset = max(0, offset)

    # 1. Fetch paginated queue items
    items_stmt = text(
        """
        SELECT po.*, 
               u_doc.first_name AS doc_first_name, u_doc.last_name AS doc_last_name,
               u_pat.first_name AS pat_first_name, u_pat.last_name AS pat_last_name,
               u_comp.first_name AS comp_first_name, u_comp.last_name AS comp_last_name
        FROM clinical.physician_orders po
        JOIN clinical.nurse_patient_assignments npa ON npa.patient_id = po.patient_id
        JOIN hospital.doctors d ON d.id = po.doctor_id
        JOIN auth.users u_doc ON u_doc.id = d.user_id
        JOIN clinical.patients p ON p.id = po.patient_id
        JOIN auth.users u_pat ON u_pat.id = p.user_id
        LEFT JOIN auth.users u_comp ON u_comp.id = po.completed_by
        WHERE npa.nurse_user_id = :nid
          AND npa.is_active = TRUE
          AND npa.shift_start <= NOW()
          AND NOW() < npa.shift_end
          AND po.status IN ('PENDING', 'IN_PROGRESS')
        ORDER BY 
          CASE po.urgency 
            WHEN 'STAT' THEN 1 
            WHEN 'URGENT' THEN 2 
            ELSE 3 
          END ASC, 
          po.created_at ASC
        LIMIT :limit OFFSET :offset
        """
    )
    res = await db.execute(items_stmt, {"nid": nurse_user_id, "limit": safe_limit, "offset": safe_offset})
    rows = res.mappings().all()
    orders = [_format_order_dict(r) for r in rows]

    # 2. Urgency and total counts
    counts_stmt = text(
        """
        SELECT 
            COUNT(*) AS total,
            COUNT(*) FILTER (WHERE po.urgency = 'STAT') AS stat_count,
            COUNT(*) FILTER (WHERE po.urgency = 'URGENT') AS urgent_count,
            COUNT(*) FILTER (WHERE po.urgency = 'ROUTINE') AS routine_count
        FROM clinical.physician_orders po
        JOIN clinical.nurse_patient_assignments npa ON npa.patient_id = po.patient_id
        WHERE npa.nurse_user_id = :nid
          AND npa.is_active = TRUE
          AND npa.shift_start <= NOW()
          AND NOW() < npa.shift_end
          AND po.status IN ('PENDING', 'IN_PROGRESS')
        """
    )
    counts_res = await db.execute(counts_stmt, {"nid": nurse_user_id})
    counts = counts_res.mappings().first() or {}

    return PhysicianOrderQueueResponse(
        orders=[PhysicianOrderResponse(**o) for o in orders],
        total=int(counts.get("total", 0) or 0),
        stat_count=int(counts.get("stat_count", 0) or 0),
        urgent_count=int(counts.get("urgent_count", 0) or 0),
        routine_count=int(counts.get("routine_count", 0) or 0),
    )


async def start_physician_order(
    order_id: UUID,
    nurse_user_id: UUID,
    ip_address: Optional[str],
    db: AsyncSession,
) -> Dict[str, Any]:
    """
    Transitions order from PENDING -> IN_PROGRESS.
    Assigns assigned_nurse_id to authenticated nurse.
    Enforces atomic conditional UPDATE (WHERE status = 'PENDING').
    """
    # 1. Fetch order to verify existence and care scope
    check_stmt = text("SELECT * FROM clinical.physician_orders WHERE id = :oid")
    check_res = await db.execute(check_stmt, {"oid": order_id})
    order = check_res.mappings().first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="ORDER_NOT_FOUND: The specified physician order does not exist.",
        )

    # 2. Check nurse care-scope for this patient
    npa_stmt = text(
        """
        SELECT 1 FROM clinical.nurse_patient_assignments
        WHERE nurse_user_id = :nid
          AND patient_id = :pid
          AND is_active = TRUE
          AND shift_start <= NOW()
          AND NOW() < shift_end
        LIMIT 1
        """
    )
    npa_res = await db.execute(npa_stmt, {"nid": nurse_user_id, "pid": order["patient_id"]})
    if not npa_res.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="NURSE_CARE_SCOPE_REQUIRED: You are not actively assigned to this patient for this shift.",
        )

    # 3. Atomic conditional update
    update_stmt = text(
        """
        UPDATE clinical.physician_orders
        SET status = 'IN_PROGRESS',
            assigned_nurse_id = :nid,
            updated_at = NOW()
        WHERE id = :oid AND status = 'PENDING'
        RETURNING *
        """
    )
    update_res = await db.execute(update_stmt, {"oid": order_id, "nid": nurse_user_id})
    updated = update_res.mappings().first()

    if not updated:
        # Conflict: order was already started or completed
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"ORDER_STATUS_CONFLICT: Cannot start order. Current status is '{order['status']}'.",
        )

    # 4. Audit logging
    await log_order_audit(
        actor_id=nurse_user_id,
        actor_role="NURSE",
        patient_id=order["patient_id"],
        action_category="ORDER_START",
        order_id=order_id,
        justification=f"Nurse acknowledged and started order {order_id} ({order['order_type']})",
        ip_address=ip_address,
        db=db,
    )

    await db.commit()
    return await get_order_by_id_with_details(order_id, db)


async def fulfill_nursing_care_order(
    order_id: UUID,
    nurse_user_id: UUID,
    payload: PhysicianOrderFulfillRequest,
    ip_address: Optional[str],
    db: AsyncSession,
) -> Dict[str, Any]:
    """
    One-click fulfillment for NURSING_CARE orders (acknowledgment-only).
    Diagnostic orders (LAB_TEST, IMAGING) MUST be fulfilled through their respective endpoints.
    Transitions status: PENDING | IN_PROGRESS -> COMPLETED.
    """
    check_stmt = text("SELECT * FROM clinical.physician_orders WHERE id = :oid")
    check_res = await db.execute(check_stmt, {"oid": order_id})
    order = check_res.mappings().first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="ORDER_NOT_FOUND: The specified physician order does not exist.",
        )

    if order["order_type"] != "NURSING_CARE":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"INVALID_FULFILLMENT_PATH: Order type '{order['order_type']}' cannot be fulfilled via direct acknowledgment. "
                   f"Please record the appropriate laboratory or imaging result.",
        )

    if order["status"] in ("COMPLETED", "DISCONTINUED"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"ORDER_TERMINAL_STATE: Order is already '{order['status']}' and cannot be modified.",
        )

    # Check nurse care-scope
    npa_stmt = text(
        """
        SELECT 1 FROM clinical.nurse_patient_assignments
        WHERE nurse_user_id = :nid
          AND patient_id = :pid
          AND is_active = TRUE
          AND shift_start <= NOW()
          AND NOW() < shift_end
        LIMIT 1
        """
    )
    npa_res = await db.execute(npa_stmt, {"nid": nurse_user_id, "pid": order["patient_id"]})
    if not npa_res.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="NURSE_CARE_SCOPE_REQUIRED: You are not actively assigned to this patient for this shift.",
        )

    # Atomic conditional update
    update_stmt = text(
        """
        UPDATE clinical.physician_orders
        SET status = 'COMPLETED',
            completed_by = :nid,
            completed_at = NOW(),
            updated_at = NOW()
        WHERE id = :oid 
          AND status IN ('PENDING', 'IN_PROGRESS')
          AND order_type = 'NURSING_CARE'
        RETURNING *
        """
    )
    update_res = await db.execute(update_stmt, {"oid": order_id, "nid": nurse_user_id})
    updated = update_res.mappings().first()

    if not updated:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="ORDER_STATUS_CONFLICT: Failed to complete order due to concurrent status change.",
        )

    # Audit logging
    notes = payload.completion_notes.strip() if payload.completion_notes else "Nursing care task acknowledged and completed."
    await log_order_audit(
        actor_id=nurse_user_id,
        actor_role="NURSE",
        patient_id=order["patient_id"],
        action_category="ORDER_FULFILL",
        order_id=order_id,
        justification=notes,
        ip_address=ip_address,
        db=db,
    )

    await db.commit()
    return await get_order_by_id_with_details(order_id, db)


async def discontinue_physician_order(
    order_id: UUID,
    doctor_id: UUID,
    doctor_user_id: UUID,
    payload: PhysicianOrderDiscontinueRequest,
    ip_address: Optional[str],
    db: AsyncSession,
) -> Dict[str, Any]:
    """
    Discontinues an active physician order.
    Enforces authorization: ONLY the ordering physician may discontinue the order.
    Transitions status: PENDING | IN_PROGRESS -> DISCONTINUED.
    Terminal states (COMPLETED, DISCONTINUED) are strictly immutable.
    """
    check_stmt = text("SELECT * FROM clinical.physician_orders WHERE id = :oid")
    check_res = await db.execute(check_stmt, {"oid": order_id})
    order = check_res.mappings().first()
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="ORDER_NOT_FOUND: The specified physician order does not exist.",
        )

    # Check ordering doctor ownership
    if str(order["doctor_id"]) != str(doctor_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="PHYSICIAN_AUTHORIZATION_FAILED: Only the ordering physician can discontinue this order.",
        )

    if order["status"] in ("COMPLETED", "DISCONTINUED"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"ORDER_TERMINAL_STATE: Order is already '{order['status']}' and cannot be discontinued.",
        )

    reason = payload.discontinue_reason.strip()
    if len(reason) < 10:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="DISCONTINUE_REASON_REQUIRED: A clinical rationale of at least 10 characters is required.",
        )

    # Atomic conditional update
    update_stmt = text(
        """
        UPDATE clinical.physician_orders
        SET status = 'DISCONTINUED',
            discontinued_by = :uid,
            discontinued_at = NOW(),
            discontinue_reason = :reason,
            updated_at = NOW()
        WHERE id = :oid 
          AND doctor_id = :did 
          AND status IN ('PENDING', 'IN_PROGRESS')
        RETURNING *
        """
    )
    update_res = await db.execute(
        update_stmt,
        {
            "oid": order_id,
            "did": doctor_id,
            "uid": doctor_user_id,
            "reason": reason,
        },
    )
    updated = update_res.mappings().first()
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="ORDER_STATUS_CONFLICT: Order could not be discontinued due to concurrent transition.",
        )

    # Audit logging
    await log_order_audit(
        actor_id=doctor_user_id,
        actor_role="DOCTOR",
        patient_id=order["patient_id"],
        action_category="ORDER_DISCONTINUE",
        order_id=order_id,
        justification=reason,
        ip_address=ip_address,
        db=db,
    )

    await db.commit()
    return await get_order_by_id_with_details(order_id, db)


async def validate_and_fulfill_order_in_transaction(
    order_id: UUID,
    patient_id: UUID,
    expected_type: str,
    record_type: str,
    record_id: UUID,
    current_user_id: UUID,
    current_user_role: str,
    ip_address: Optional[str],
    db: AsyncSession,
    lab_code: Optional[str] = None,
) -> None:
    """
    Validates and marks an order COMPLETED inside the caller's active database transaction.
    If validation fails:
      - Logs ORDER_FULFILL_REJECTED to clinical security audit log.
      - Raises appropriate HTTPException (404, 422, 409).
    If validation succeeds:
      - Atomically updates physician_order to COMPLETED, recording result_record_type and result_record_id.
      - Logs ORDER_FULFILL to clinical security audit log.
    Caller manages commit/rollback.
    """
    # 1. Fetch order FOR UPDATE
    fetch_stmt = text(
        """
        SELECT * FROM clinical.physician_orders
        WHERE id = :oid
        FOR UPDATE
        """
    )
    fetch_res = await db.execute(fetch_stmt, {"oid": order_id})
    order = fetch_res.mappings().first()

    if not order:
        await log_order_audit_isolated(
            actor_id=current_user_id,
            actor_role=current_user_role,
            patient_id=patient_id,
            action_category="ORDER_FULFILL_REJECTED",
            order_id=order_id,
            justification=f"Order fulfillment rejected: Order {order_id} does not exist.",
            ip_address=ip_address,
        )
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"ORDER_NOT_FOUND: Referenced physician order '{order_id}' was not found.",
        )

    # 2. Patient match validation
    if str(order["patient_id"]) != str(patient_id):
        await log_order_audit_isolated(
            actor_id=current_user_id,
            actor_role=current_user_role,
            patient_id=patient_id,
            action_category="ORDER_FULFILL_REJECTED",
            order_id=order_id,
            justification=f"Order fulfillment rejected: Patient mismatch (order patient {order['patient_id']} != record patient {patient_id})",
            ip_address=ip_address,
        )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"CROSS_PATIENT_FULFILLMENT_PROHIBITED: Order {order_id} belongs to a different patient.",
        )

    # 3. Order type match validation
    if order["order_type"] != expected_type:
        await log_order_audit_isolated(
            actor_id=current_user_id,
            actor_role=current_user_role,
            patient_id=patient_id,
            action_category="ORDER_FULFILL_REJECTED",
            order_id=order_id,
            justification=f"Order fulfillment rejected: Type mismatch (order is {order['order_type']}, endpoint is {expected_type})",
            ip_address=ip_address,
        )
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"ORDER_TYPE_MISMATCH: Order requires '{order['order_type']}', cannot fulfill via '{expected_type}' endpoint.",
        )

    # 4. Biomarker code validation (for LAB_TEST)
    if expected_type == "LAB_TEST" and lab_code:
        clean_lab = lab_code.upper().strip()
        order_code = order["order_code"].upper().strip()
        matched = False

        if order_code in LAB_CODE_ALIASES:
            matched = clean_lab in LAB_CODE_ALIASES[order_code]
        else:
            matched = (clean_lab == order_code)

        if not matched:
            await log_order_audit_isolated(
                actor_id=current_user_id,
                actor_role=current_user_role,
                patient_id=patient_id,
                action_category="ORDER_FULFILL_REJECTED",
                order_id=order_id,
                justification=f"Order fulfillment rejected: Biomarker mismatch (order requires {order_code}, provided {clean_lab})",
                ip_address=ip_address,
            )
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"ORDER_BIOMARKER_MISMATCH: Order requires biomarker '{order_code}', but '{clean_lab}' was recorded.",
            )

    # 5. Status validation: must be PENDING or IN_PROGRESS
    if order["status"] in ("COMPLETED", "DISCONTINUED"):
        await log_order_audit_isolated(
            actor_id=current_user_id,
            actor_role=current_user_role,
            patient_id=patient_id,
            action_category="ORDER_FULFILL_REJECTED",
            order_id=order_id,
            justification=f"Order fulfillment rejected: Order already terminal ({order['status']})",
            ip_address=ip_address,
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"ORDER_ALREADY_TERMINAL: Order is in terminal state '{order['status']}' and cannot be fulfilled again.",
        )

    # 6. Execute atomic update
    update_stmt = text(
        """
        UPDATE clinical.physician_orders
        SET status = 'COMPLETED',
            completed_by = :uid,
            completed_at = NOW(),
            result_record_type = :rtype,
            result_record_id = :rid,
            updated_at = NOW()
        WHERE id = :oid AND status IN ('PENDING', 'IN_PROGRESS')
        """
    )
    update_res = await db.execute(
        update_stmt,
        {
            "oid": order_id,
            "uid": current_user_id,
            "rtype": record_type,
            "rid": record_id,
        },
    )
    if update_res.rowcount == 0:
        await log_order_audit(
            actor_id=current_user_id,
            actor_role=current_user_role,
            patient_id=patient_id,
            action_category="ORDER_FULFILL_REJECTED",
            order_id=order_id,
            justification="Concurrent status modification prevented order completion.",
            ip_address=ip_address,
            db=db,
        )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="CONCURRENT_ORDER_MODIFICATION: Order status changed concurrently. Fulfillment aborted.",
        )

    # 7. Write audit log for successful fulfillment
    await log_order_audit(
        actor_id=current_user_id,
        actor_role=current_user_role,
        patient_id=patient_id,
        action_category="ORDER_FULFILL",
        order_id=order_id,
        justification=f"Order fulfilled with {record_type} record {record_id}",
        ip_address=ip_address,
        db=db,
    )


async def get_order_by_id_with_details(order_id: UUID, db: AsyncSession) -> Dict[str, Any]:
    """
    Fetches a single physician order by ID enriched with doctor and patient presentation details.
    """
    stmt = text(
        """
        SELECT po.*, 
               u_doc.first_name AS doc_first_name, u_doc.last_name AS doc_last_name,
               u_pat.first_name AS pat_first_name, u_pat.last_name AS pat_last_name,
               u_comp.first_name AS comp_first_name, u_comp.last_name AS comp_last_name
        FROM clinical.physician_orders po
        JOIN hospital.doctors d ON d.id = po.doctor_id
        JOIN auth.users u_doc ON u_doc.id = d.user_id
        JOIN clinical.patients p ON p.id = po.patient_id
        JOIN auth.users u_pat ON u_pat.id = p.user_id
        LEFT JOIN auth.users u_comp ON u_comp.id = po.completed_by
        WHERE po.id = :oid
        LIMIT 1
        """
    )
    res = await db.execute(stmt, {"oid": order_id})
    row = res.mappings().first()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="ORDER_NOT_FOUND: Physician order not found.",
        )
    return _format_order_dict(row)


def _format_order_dict(row: Any) -> Dict[str, Any]:
    """
    Converts a database mapping row into a clean dictionary conforming to PhysicianOrderResponse.
    """
    doc_first = row.get("doc_first_name") or ""
    doc_last = row.get("doc_last_name") or ""
    doc_name = f"Dr. {doc_first} {doc_last}".strip() if (doc_first or doc_last) else None

    pat_first = row.get("pat_first_name") or ""
    pat_last = row.get("pat_last_name") or ""
    pat_name = f"{pat_first} {pat_last}".strip() if (pat_first or pat_last) else None

    comp_first = row.get("comp_first_name") or ""
    comp_last = row.get("comp_last_name") or ""
    comp_name = f"{comp_first} {comp_last}".strip() if (comp_first or comp_last) else None

    return {
        "id": row["id"],
        "patient_id": row["patient_id"],
        "doctor_id": row["doctor_id"],
        "order_type": row["order_type"],
        "order_code": row["order_code"],
        "order_title": row["order_title"],
        "clinical_instructions": row["clinical_instructions"],
        "urgency": row["urgency"],
        "status": row["status"],
        "assigned_nurse_id": row["assigned_nurse_id"],
        "completed_by": row["completed_by"],
        "completed_at": row["completed_at"],
        "discontinued_by": row["discontinued_by"],
        "discontinued_at": row["discontinued_at"],
        "discontinue_reason": row["discontinue_reason"],
        "result_record_type": row["result_record_type"],
        "result_record_id": row["result_record_id"],
        "idempotency_key": row["idempotency_key"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
        "doctor_name": doc_name,
        "patient_name": pat_name,
        "completed_by_name": comp_name,
    }
