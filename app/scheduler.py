from __future__ import annotations

from celery.schedules import crontab

from app.worker import celery_app


celery_app.conf.beat_schedule = {
    "daily-report": {
        "task": "run_workflow",
        "schedule": crontab(hour=7, minute=0),
        "args": ["content.daily_report"],
    },
    "health-check": {
        "task": "run_workflow",
        "schedule": crontab(minute="*/10"),
        "args": ["content.health_check"],
    },
}
