from celery import Celery
from celery.schedules import crontab
from app.core.config import settings
import app.models  # noqa: F401  (registers every table before any task runs)

celery_app = Celery(
    "seenby",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=[
        "workers.tasks.scan_tasks",
        "workers.tasks.digest_tasks",
        "workers.tasks.report_tasks",
        "workers.tasks.content_tasks",
        "workers.tasks.maintenance_tasks",
        "workers.tasks.free_audit_tasks",
        "workers.tasks.traffic_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    # Bound task runtime so a hung provider call can't pin a worker forever.
    # A full 4-platform scan (~112 sequential calls) normally finishes in
    # minutes; these leave generous headroom. soft_time_limit raises
    # SoftTimeLimitExceeded (catchable); time_limit is the hard SIGKILL ceiling.
    task_soft_time_limit=1500,  # 25 min
    task_time_limit=1800,       # 30 min
    # Don't let task results accumulate in Redis indefinitely.
    result_expires=86400,       # 24h
    beat_schedule={
        "weekly-digest-monday-9am-utc": {
            "task": "workers.tasks.digest_tasks.send_all_weekly_digests",
            "schedule": crontab(hour=9, minute=0, day_of_week=1),
        },
        "daily-report-check-9am-utc": {
            "task": "workers.tasks.report_tasks.check_and_generate_due_reports",
            "schedule": crontab(hour=9, minute=0),
        },
        "daily-data-retention-4am-utc": {
            "task": "workers.tasks.maintenance_tasks.run_data_retention",
            "schedule": crontab(hour=4, minute=0),
        },
        # Scheduled scans: 18:00 UTC = 2 AM Malaysia time. Only clients with
        # auto_scan_enabled whose cadence has passed are queued, staggered.
        "scheduled-scans-daily-6pm-utc": {
            "task": "workers.tasks.scan_tasks.run_scheduled_scans",
            "schedule": crontab(hour=18, minute=0),
        },
        # GA4 AI-referral sync: 19:00 UTC = 3 AM Malaysia time, after the
        # scheduled scans start. Re-pulls the current and previous month so
        # last month's total settles once GA4 finishes processing it.
        "ga4-traffic-sync-daily-7pm-utc": {
            "task": "workers.tasks.traffic_tasks.sync_all_ga4_traffic",
            "schedule": crontab(hour=19, minute=0),
        },
        "reap-stale-scans-every-15min": {
            "task": "workers.tasks.maintenance_tasks.run_stale_scan_reaper",
            "schedule": crontab(minute="*/15"),
        },
    },
)
