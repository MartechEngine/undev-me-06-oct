from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import get_logger
from app.db.session import SessionLocal
from app.models.credit_reservation import CreditReservation
from app.services.budgets_events import publish_budget_update

logger = get_logger(__name__)

_task: Optional[asyncio.Task] = None
_stop_event: Optional[asyncio.Event] = None


def extend_near_expiry_reservations(
    db: Session,
    *,
    threshold_seconds: int,
    extension_seconds: int,
) -> int:
    """Extend 'active' reservations expiring within the threshold.

    Returns number of reservations extended.
    """
    now = datetime.now(timezone.utc)
    threshold_time = now + timedelta(seconds=int(threshold_seconds))

    q = (
        db.query(CreditReservation)
        .filter(CreditReservation.status == "active")
        .filter(CreditReservation.expires_at <= threshold_time)
    )
    rows = q.all()
    count = 0
    extended_recs = []
    for rec in rows:
        try:
            rec.expires_at = rec.expires_at + timedelta(seconds=int(extension_seconds))
            db.add(rec)
            count += 1
            extended_recs.append(rec)
        except Exception:
            # continue best-effort on individual record failures
            continue
    if count:
        try:
            db.commit()
            # Publish budget updates for extended reservations when project context is available
            now_iso = datetime.now(timezone.utc).isoformat()
            for rec in extended_recs:
                try:
                    meta = getattr(rec, "meta", {}) or {}
                    pid = meta.get("project_id")
                    if isinstance(pid, int):
                        publish_budget_update(
                            project_id=int(pid),
                            envelope_id=f"reservation:{rec.reservation_key}",
                            payload={
                                "reserved": int(rec.reserved_amount or 0),
                                "committed": int(rec.committed_amount or 0),
                                "refunded": int(rec.refunded_amount or 0),
                                "status": str(rec.status or "active"),
                                "timestamp": now_iso,
                                "expires_at": rec.expires_at.isoformat() if rec.expires_at else None,
                                "saved": 0,
                            },
                        )
                except Exception:
                    continue
        except Exception as e:
            db.rollback()
            logger.error("Reservation extension commit failed", exc_info=e)
            return 0
    return count


async def _reservation_extension_loop(stop_event: asyncio.Event):
    interval = int(getattr(settings, "CREDIT_RESERVATION_EXTENSION_INTERVAL_SECONDS", 120))
    threshold = int(getattr(settings, "CREDIT_RESERVATION_EXTENSION_THRESHOLD_SECONDS", 900))
    extension = int(getattr(settings, "CREDIT_RESERVATION_EXTENSION_SECONDS", 3600))

    logger.info(
        "Starting reservation extension worker",
        extra={
            "interval": interval,
            "threshold_seconds": threshold,
            "extension_seconds": extension,
        },
    )

    while not stop_event.is_set():
        db = SessionLocal()
        try:
            # First, expire any holds past their expires_at
            expired = _expire_past_due_reservations(db)
            if expired:
                logger.info("Expired reservations", extra={"count": expired})

            # Then, extend near-expiry reservations (long-running scans)
            extended = extend_near_expiry_reservations(db, threshold_seconds=threshold, extension_seconds=extension)
            if extended:
                logger.info("Extended expiring reservations", extra={"count": extended})
        except Exception as e:
            logger.error("Reservation maintenance iteration failed", exc_info=e)
        finally:
            db.close()
        # Sleep in small chunks to respond faster to stop signal
        slept = 0
        while slept < interval and not stop_event.is_set():
            await asyncio.sleep(1)
            slept += 1

    logger.info("Reservation extension worker stopped")


async def start_reservation_extension_worker() -> None:
    global _task, _stop_event
    if _task is not None and not _task.done():
        return
    _stop_event = asyncio.Event()
    _task = asyncio.create_task(_reservation_extension_loop(_stop_event))


async def stop_reservation_extension_worker() -> None:
    global _task, _stop_event
    try:
        if _stop_event is not None:
            _stop_event.set()
        if _task is not None:
            await _task
    finally:
        _task = None
        _stop_event = None


def _expire_past_due_reservations(db: Session) -> int:
    """Mark 'active' reservations whose expires_at is in the past as 'expired'."""
    now = datetime.now(timezone.utc)
    q = (
        db.query(CreditReservation)
        .filter(CreditReservation.status == "active")
        .filter(CreditReservation.expires_at <= now)
    )
    rows = q.all()
    count = 0
    expired_recs = []
    for rec in rows:
        try:
            rec.status = "expired"
            db.add(rec)
            count += 1
            expired_recs.append(rec)
        except Exception:
            continue
    if count:
        try:
            db.commit()
            # Publish budget updates for expirations when project context is available
            now_iso = datetime.now(timezone.utc).isoformat()
            for rec in expired_recs:
                try:
                    meta = getattr(rec, "meta", {}) or {}
                    pid = meta.get("project_id")
                    if isinstance(pid, int):
                        publish_budget_update(
                            project_id=int(pid),
                            envelope_id=f"reservation:{rec.reservation_key}",
                            payload={
                                "reserved": int(rec.reserved_amount or 0),
                                "committed": int(rec.committed_amount or 0),
                                "refunded": int(rec.refunded_amount or 0),
                                "status": "expired",
                                "timestamp": now_iso,
                                "expires_at": rec.expires_at.isoformat() if rec.expires_at else None,
                                "saved": 0,
                            },
                        )
                except Exception:
                    continue
        except Exception:
            db.rollback()
            return 0
    return count
