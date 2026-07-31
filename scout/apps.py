import os
import sys

from django.apps import AppConfig

MANAGEMENT_COMMANDS_TO_SKIP = {
    'migrate', 'makemigrations', 'collectstatic', 'shell', 'createsuperuser', 'test',
}


class ScoutConfig(AppConfig):
    name = 'scout'
    default_auto_field = 'django.db.models.BigAutoField'

    def ready(self):
        if any(cmd in sys.argv for cmd in MANAGEMENT_COMMANDS_TO_SKIP):
            return

        is_runserver = 'runserver' in sys.argv
        is_autoreload_watcher = is_runserver and '--noreload' not in sys.argv and os.environ.get('RUN_MAIN') != 'true'
        if is_autoreload_watcher:
            # This is the outer watcher process spawned by Django's
            # StatReloader; it never serves requests, only the child it
            # forks (which has RUN_MAIN='true') does. Starting the
            # scheduler here would run every job twice.
            return

        from . import scheduler
        scheduler.start()
