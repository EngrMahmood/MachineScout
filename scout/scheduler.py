import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

logger = logging.getLogger(__name__)

_scheduler = None
JOB_ID_PREFIX = "saved_search_"


def _run_job(saved_search_id):
    # Imported lazily so this module has no hard dependency on the DB/app
    # registry being ready at import time.
    from .matching import run_saved_search
    from .models import SavedSearch

    try:
        saved_search = SavedSearch.objects.get(id=saved_search_id, is_active=True)
    except SavedSearch.DoesNotExist:
        return
    logger.info("Running scheduled scrape for saved search %s", saved_search.name)
    run_saved_search(saved_search)


def sync_jobs():
    """Reconcile APScheduler's jobs with the current set of active SavedSearches."""
    from .models import SavedSearch

    if _scheduler is None:
        return

    active_ids = set()
    for saved_search in SavedSearch.objects.filter(is_active=True):
        job_id = f"{JOB_ID_PREFIX}{saved_search.id}"
        active_ids.add(job_id)
        _scheduler.add_job(
            _run_job,
            trigger=IntervalTrigger(hours=saved_search.interval_hours),
            id=job_id,
            args=[saved_search.id],
            replace_existing=True,
            max_instances=1,
            coalesce=True,
        )

    for job in _scheduler.get_jobs():
        if job.id.startswith(JOB_ID_PREFIX) and job.id not in active_ids:
            _scheduler.remove_job(job.id)


def start():
    """Idempotent: safe to call more than once, only the first call does anything."""
    global _scheduler
    if _scheduler is not None:
        return
    _scheduler = BackgroundScheduler()
    _scheduler.start()
    sync_jobs()
    logger.info("MachineScout scheduler started with %d job(s)", len(_scheduler.get_jobs()))
