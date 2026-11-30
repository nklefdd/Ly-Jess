from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from bot.runner import LyJessBot


class Command(BaseCommand):
    help = "Запускає Discord-бота Ly-Jess"

    def handle(self, *args, **options):
        if not settings.DISCORD_BOT_TOKEN:
            raise CommandError("Задайте DISCORD_BOT_TOKEN у файлі .env")
        LyJessBot().run(settings.DISCORD_BOT_TOKEN, log_handler=None)
