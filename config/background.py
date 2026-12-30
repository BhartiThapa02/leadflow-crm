"""Run slow work (AI calls, emails) without making the user wait."""

import logging
import threading

from django.conf import settings
from django.db import connection, transaction

logger = logging.getLogger(__name__)


def run_in_background(task, *args):
    """Start a Celery task after the database has saved the current changes.

    With Redis, a Celery worker does the job. Free hosting has no worker, so
    without Redis a thread inside the web server does it instead. A thread's
    job is lost if the server restarts, which is why Celery is the better choice.
    """

    def start():
        if settings.BACKGROUND_JOBS_INLINE:
            task(*args)
        elif settings.REDIS_URL:
            try:
                task.delay(*args)
            except Exception:
                # The lead is already saved, so a Redis problem must not lose it.
                logger.exception("Could not queue %s", task.name)
        else:
            threading.Thread(target=_run, args=(task, args), daemon=True).start()

    transaction.on_commit(start)


def _run(task, args):
    try:
        task(*args)
    except Exception:
        logger.exception("Background job %s failed", task.name)
    finally:
        connection.close()