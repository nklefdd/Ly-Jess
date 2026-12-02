from django.apps import AppConfig


class BotConfig(AppConfig):
    name = "bot"
    verbose_name = "Discord-бот"

    def ready(self):
        from . import order_signals  # noqa: F401
