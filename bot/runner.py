import logging

import discord
from asgiref.sync import sync_to_async
from discord import app_commands

from .linking import LinkError, get_user_by_discord_id, link_discord, unlink_discord

logger = logging.getLogger(__name__)

NOT_LINKED = (
    "Ваш Discord ще не прив'язаний до акаунта Ly-Jess. "
    "Згенеруйте код у профілі на сайті й надішліть `/link КОД`."
)


def account_name(user):
    """Як показати акаунт у повідомленнях бота: ім'я або телефон."""
    return user.get_full_name() or user.phone or user.username


class LyJessBot(discord.Client):
    def __init__(self):
        super().__init__(intents=discord.Intents.default())
        self.tree = app_commands.CommandTree(self)
        register_commands(self.tree)

    async def setup_hook(self):
        await self.tree.sync()

    async def on_ready(self):
        logger.info("Discord-бот запущений як %s", self.user)


def register_commands(tree):
    @tree.command(name="link", description="Прив'язати акаунт Ly-Jess за кодом із сайту")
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
    async def me(interaction: discord.Interaction):
        user = await sync_to_async(get_user_by_discord_id)(interaction.user.id)
        if user is None:
            await interaction.response.send_message(NOT_LINKED, ephemeral=True)
            return
        await interaction.response.send_message(
            f"Акаунт: **{account_name(user)}**", ephemeral=True
        )

    @tree.command(name="unlink", description="Відв'язати Discord від акаунта Ly-Jess")
    async def unlink(interaction: discord.Interaction):
        user = await sync_to_async(get_user_by_discord_id)(interaction.user.id)
        if user is None:
            await interaction.response.send_message(NOT_LINKED, ephemeral=True)
            return
        await sync_to_async(unlink_discord)(user)
        await interaction.response.send_message("Discord відв'язано.", ephemeral=True)
