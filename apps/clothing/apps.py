from django.apps import AppConfig


class ClothingConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.clothing'
    label = 'clothing'

    def ready(self):
        from config import guest_access  # Register login signal.
