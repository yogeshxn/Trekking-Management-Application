import os
from urllib.parse import urlsplit, urlunsplit

from celery import Celery
from celery.schedules import crontab


redis_url = os.environ.get('TMA_REDIS_URL', 'redis://localhost:6379/0')
redis_parts = urlsplit(redis_url)
redis_result_url = urlunsplit(redis_parts._replace(path='/2'))
timezone = os.environ.get('TMA_TIMEZONE', 'UTC')
reminder_hour = int(os.environ.get('TMA_REMINDER_HOUR', '9'))
reminder_minute = int(os.environ.get('TMA_REMINDER_MINUTE', '0'))
report_hour = int(os.environ.get('TMA_REPORT_HOUR', '9'))
report_minute = int(os.environ.get('TMA_REPORT_MINUTE', '0'))

for setting_name, setting_value, upper_bound in (
    ('TMA_REMINDER_HOUR', reminder_hour, 23),
    ('TMA_REMINDER_MINUTE', reminder_minute, 59),
    ('TMA_REPORT_HOUR', report_hour, 23),
    ('TMA_REPORT_MINUTE', report_minute, 59),
):
    if not 0 <= setting_value <= upper_bound:
        raise ValueError(f'{setting_name} must be between 0 and {upper_bound}.')

celery_app = Celery(
    'trekking_management',
    broker=redis_url,
    backend=os.environ.get('TMA_CELERY_RESULT_BACKEND', redis_result_url),
    include=['tasks'],
)
celery_app.conf.update(
    timezone=timezone,
    enable_utc=True,
    task_track_started=True,
    result_expires=3600,
    beat_schedule={
        'daily-upcoming-trek-reminders': {
            'task': 'tasks.send_daily_reminders',
            'schedule': crontab(hour=reminder_hour, minute=reminder_minute),
        },
        'monthly-trekking-activity-report': {
            'task': 'tasks.send_monthly_activity_report',
            'schedule': crontab(day_of_month='1', hour=report_hour, minute=report_minute),
        },
    },
)
