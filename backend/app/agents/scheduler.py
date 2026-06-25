"""
AURA Scheduler — APScheduler-based periodic autonomous scanning.

Runs all 5 pattern detectors every 6 hours by default.
The scheduler is started during FastAPI lifespan and runs in-process.
"""

import asyncio
import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from backend.app.agents.autonomous_engine import run_full_autonomous_scan

logger = logging.getLogger("aura.scheduler")

# =====================================================================
# APScheduler Instance (Singleton)
# =====================================================================
scheduler = AsyncIOScheduler()


def start_autonomous_scheduler(interval_hours: int = 6):
    """
    Starts the APScheduler with the autonomous scan job.
    Called during FastAPI lifespan startup.
    
    Args:
        interval_hours: How often to run the full scan (default: 6 hours)
    """
    if scheduler.running:
        logger.warning("Scheduler is already running. Skipping duplicate start.")
        return
    
    scheduler.add_job(
        _run_scan_wrapper,
        trigger=IntervalTrigger(hours=interval_hours),
        id="aura_autonomous_scan",
        name="AURA Autonomous Pattern Detection Scan",
        replace_existing=True,
        max_instances=1,
        misfire_grace_time=300,  # 5 min grace period
    )
    
    scheduler.start()
    logger.info(f"[OK] AURA Autonomous Scheduler started -- scanning every {interval_hours} hours")


def stop_autonomous_scheduler():
    """Gracefully shut down the scheduler during app teardown."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("[STOPPED] AURA Autonomous Scheduler stopped")


async def _run_scan_wrapper():
    """Wrapper to run the async scan in the scheduler context."""
    try:
        total = await run_full_autonomous_scan()
        logger.info(f"Scheduled scan completed: {total} alert(s) generated")
    except Exception as e:
        logger.error(f"Scheduled scan failed: {str(e)}")


async def trigger_manual_scan() -> int:
    """
    Manually trigger a scan (e.g., via API endpoint).
    Returns the number of alerts generated.
    """
    logger.info("Manual scan triggered via API")
    return await run_full_autonomous_scan()
