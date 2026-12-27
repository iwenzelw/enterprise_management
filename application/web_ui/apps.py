"""Конфигурация Django-приложения для серверного веб-интерфейса (HTML-шаблоны)."""

from django.apps import AppConfig


class WebUiConfig(AppConfig):
    """Настройки приложения web_ui."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'web_ui'
    verbose_name = 'Веб-интерфейс'
