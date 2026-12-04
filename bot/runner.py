import logging

import discord
from asgiref.sync import sync_to_async
from discord import app_commands
from discord.ext import tasks
from django.db import OperationalError, close_old_connections

from .linking import LinkError, get_user_by_discord_id, link_discord, unlink_discord
from .stock_alerts import deliver_stock_alerts

logger = logging.getLogger(__name__)

NOT_LINKED = (
    "Ваш Discord ще не прив'язаний до акаунта Ly-Jess. "
    "Згенеруйте код у профілі на сайті й надішліть `/link КОД`."
)


def account_name(user):
    return user.get_full_name() or user.phone or user.username


@sync_to_async(thread_sensitive=False)
def check_stock_alerts():
    try:
        deliver_stock_alerts()
    finally:
        close_old_connections()


class LyJessBot(discord.Client):
    def __init__(self):
        super().__init__(intents=discord.Intents.default())
        self.tree = app_commands.CommandTree(self)
        register_commands(self.tree)

    async def setup_hook(self):
        await self.tree.sync()
        self.stock_alerts.add_exception_type(OperationalError)
        self.stock_alerts.start()

    async def close(self):
        self.stock_alerts.cancel()
        await super().close()

    @tasks.loop(seconds=60)
    async def stock_alerts(self):
        await check_stock_alerts()

    async def on_ready(self):
        logger.info("Discord-бот запущений як %s", self.user)


def register_commands(tree):
    @tree.command(name="link", description="Прив'язати акаунт Ly-Jess за кодом із сайту")
    @app_commands.allowed_installs(guilds=True, users=True)
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    @app_commands.describe(code="Код із профілю на сайті")
    async def link(interaction: discord.Interaction, code: str):
        try:
            user = await sync_to_async(link_discord)(code, interaction.user.id)
        except LinkError as exc:
            await interaction.response.send_message(str(exc), ephemeral=True)
            return
        await interaction.response.send_message(
            f"Готово! Discord прив'язано до акаунта **{account_name(user)}**. "
            "Сюди приходитимуть сповіщення про ваші замовлення.",
            ephemeral=True,
        )

    @tree.command(name="me", description="Показати прив'язаний акаунт Ly-Jess")
    @app_commands.allowed_installs(guilds=True, users=True)
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    async def me(interaction: discord.Interaction):
        user = await sync_to_async(get_user_by_discord_id)(interaction.user.id)
        if user is None:
            await interaction.response.send_message(NOT_LINKED, ephemeral=True)
            return
        await interaction.response.send_message(
            f"Акаунт: **{account_name(user)}**", ephemeral=True
        )

    @tree.command(name="unlink", description="Відв'язати Discord від акаунта Ly-Jess")
    @app_commands.allowed_installs(guilds=True, users=True)
    @app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
    async def unlink(interaction: discord.Interaction):
        user = await sync_to_async(get_user_by_discord_id)(interaction.user.id)
        if user is None:
            await interaction.response.send_message(NOT_LINKED, ephemeral=True)
            return
        await sync_to_async(unlink_discord)(user)
        await interaction.response.send_message("Discord відв'язано.", ephemeral=True)
