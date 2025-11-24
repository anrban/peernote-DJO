from django.apps import AppConfig

class NotesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'notes'

    def ready(self):
        # Load signal handlers (Mongo real-time logging)
        from . import signals  # noqa: F401