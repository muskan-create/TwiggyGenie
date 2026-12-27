"""
TwiggyGenie - Order Status Simulator

Automatically simulates restaurant order progress.

Order lifecycle:
placed
  -> confirmed
  -> preparing
  -> ready
  -> out_for_delivery
  -> delivered
"""

import asyncio
import logging

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Order

from app.order_service import advance_order_status


# ============================================================
# CONFIGURATION
# ============================================================

logger = logging.getLogger("twiggygenie.simulator")

SIMULATOR_INTERVAL_SECONDS = 10

ORDER_STATUS_INTERVAL_SECONDS = 30

ACTIVE_STATUSES = [
    "placed",
    "confirmed",
    "preparing",
    "ready",
    "out_for_delivery"
]


# ============================================================
# STATE
# ============================================================

_simulator_task = None

_simulator_running = False


# ============================================================
# TIME HELPERS
# ============================================================

def get_utc_time():
    return datetime.now(timezone.utc)


def get_elapsed_seconds(timestamp):
    """
    Calculate elapsed time safely.

    SQLite may return timezone-naive timestamps.
    """

    if timestamp is None:
        return 0

    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(
            tzinfo=timezone.utc
        )

    return (
        get_utc_time() - timestamp
    ).total_seconds()


# ============================================================
# SIMULATOR CORE
# ============================================================

def process_pending_orders(
    db: Session,
    interval_seconds: int = ORDER_STATUS_INTERVAL_SECONDS
) -> dict:
    """
    Process orders whose status has been unchanged
    for the configured interval.
    """

    processed = []

    failed = []

    orders = (
        db.query(Order)
        .filter(
            Order.status.in_(ACTIVE_STATUSES)
        )
        .order_by(Order.created_at.asc())
        .all()
    )

    for order in orders:

        try:

            elapsed = get_elapsed_seconds(
                order.updated_at
            )

            if elapsed < interval_seconds:
                continue

            order_number = order.order_number

            previous_status = order.status

            result = advance_order_status(
                db,
                order_number
            )

            processed.append({
                "order_number": order_number,
                "previous_status": previous_status,
                "current_status": result["current_status"]
            })

        except Exception as exc:

            logger.exception(
                "Failed to process order %s",
                getattr(order, "order_number", "unknown")
            )

            failed.append({
                "order_number": getattr(
                    order,
                    "order_number",
                    None
                ),
                "error": str(exc)
            })

            db.rollback()

    return {
        "success": len(failed) == 0,
        "processed_count": len(processed),
        "failed_count": len(failed),
        "processed_orders": processed,
        "failed_orders": failed
    }


# ============================================================
# BACKGROUND LOOP
# ============================================================

async def simulator_loop():
    """
    Run the order simulator continuously.

    Each cycle checks whether an order is ready
    for its next simulated status.
    """

    global _simulator_running

    _simulator_running = True

    logger.info("TwiggyGenie order simulator started.")

    while _simulator_running:

        db = SessionLocal()

        try:

            result = process_pending_orders(db)

            if result["processed_count"] > 0:

                logger.info(
                    "Simulator updated %s orders.",
                    result["processed_count"]
                )

        except Exception:

            logger.exception(
                "Unexpected error in simulator loop."
            )

        finally:

            db.close()

        await asyncio.sleep(
            SIMULATOR_INTERVAL_SECONDS
        )

    logger.info("TwiggyGenie order simulator stopped.")


# ============================================================
# START SIMULATOR
# ============================================================

async def start_order_simulator():
    """
    Start the simulator as a background asyncio task.

    Calling this function multiple times will not
    create duplicate simulator tasks.
    """

    global _simulator_task

    if (
        _simulator_task is not None
        and not _simulator_task.done()
    ):
        logger.warning(
            "Order simulator is already running."
        )

        return

    _simulator_task = asyncio.create_task(
        simulator_loop()
    )

    logger.info("Order simulator task created.")


# ============================================================
# STOP SIMULATOR
# ============================================================

async def stop_order_simulator():
    """
    Stop the background simulator gracefully.
    """

    global _simulator_running
    global _simulator_task

    _simulator_running = False

    if _simulator_task is not None:

        _simulator_task.cancel()

        try:

            await _simulator_task

        except asyncio.CancelledError:

            pass

        finally:

            _simulator_task = None

    logger.info("Order simulator shutdown complete.")


# ============================================================
# MANUAL SIMULATION
# ============================================================

def simulate_order_step(
    db: Session,
    order_number: str
) -> dict:
    """
    Manually advance a specific order by one step.

    Useful for development and demonstrations.
    """

    order = (
        db.query(Order)
        .filter(
            Order.order_number == order_number
        )
        .first()
    )

    if order is None:

        raise ValueError("Order not found.")

    previous_status = order.status

    result = advance_order_status(
        db,
        order_number
    )

    return {
        "success": True,
        "order_number": order_number,
        "previous_status": previous_status,
        "current_status": result["current_status"]
    }


# ============================================================
# SIMULATOR HEALTH
# ============================================================

def get_simulator_status() -> dict:
    """
    Return current simulator health information.
    """

    running = (
        _simulator_task is not None
        and not _simulator_task.done()
    )

    return {
        "running": running,
        "check_interval_seconds": SIMULATOR_INTERVAL_SECONDS,
        "status_update_interval_seconds": (
            ORDER_STATUS_INTERVAL_SECONDS
        ),
        "supported_statuses": ACTIVE_STATUSES + ["delivered"]
    }