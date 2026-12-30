from django.apps import AppConfig


class AiConfig(AppConfig):
    name = "ai"

    def ready(self):
        # embed_fact lives in knowledge.py, so tell Celery about it.
        from . import knowledge  # noqa: F401