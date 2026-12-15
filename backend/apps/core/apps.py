from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.core'
    verbose_name = 'Core'

    def ready(self):
        import apps.core.audit_logging  # noqa: F401 – connect signals
        import apps.core.checks  # noqa: F401 – register system checks
