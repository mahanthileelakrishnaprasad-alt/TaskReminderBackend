from django.apps import AppConfig


class TaskappConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "TaskApp"

    def ready(self):
        import TaskApp.signalis # or wherever your @receiver lives