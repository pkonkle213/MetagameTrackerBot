"""Discord client construction and lifecycle orchestration."""

import logging
from pathlib import Path
from typing import Any

import discord
from discord import Guild, Interaction, Member, app_commands
from discord.ext import commands

import timedposts.automated_paid_users as paid_users
from checks import isMTStore, isMTSubmitter
from data.command_invocations_data import (
    EnsureCommandInvocationsTable,
    LogCommandInvocation,
)
from discord_messages import MessageUser
from services.interaction_context_service import GetObjectsFromInteraction
from services.extension_loader import load_extensions
from services.store_registration_service import NewStoreRegistration
from services.stripe_webhook_service import start_webhook_server
from services.sync_service import sync_commands
from settings import BOTGUILDID, HTTP_SERVER_PORT, PHILID
from bot_scheduled_jobs import start_scheduled_jobs

logger = logging.getLogger(__name__)


class DatabaseCommandTree(app_commands.CommandTree):
    """Attach the channel's database context before each slash command."""

    async def interaction_check(self, interaction: Interaction) -> bool:
        interaction.extras["db_object"] = await GetObjectsFromInteraction(interaction)
        return True


class StoreBot(commands.Bot):
    """Bot client that owns HTTP resources and one-time startup work."""

    def __init__(self, *, command_directory: Path, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.command_directory = command_directory
        self.webhook_runner: Any | None = None
        self._initialized = False

    async def setup_hook(self) -> None:
        self.webhook_runner = await start_webhook_server(self, port=HTTP_SERVER_PORT)
        try:
            await load_extensions(self, self.command_directory)
            await sync_commands(self, BOTGUILDID)
        except Exception:
            await self.webhook_runner.cleanup()
            self.webhook_runner = None
            raise

    async def close(self) -> None:
        try:
            if self.webhook_runner is not None:
                await self.webhook_runner.cleanup()
                self.webhook_runner = None
        finally:
            await super().close()

    async def initialize_once(self) -> None:
        """Initialize persistent bot state once, including after reconnects."""
        if self._initialized:
            return
        await EnsureCommandInvocationsTable()
        await paid_users.InitializePaidData()
        start_scheduled_jobs(self)
        self._initialized = True
        logger.info("Bot initialization completed")


def create_bot() -> StoreBot:
    intents = discord.Intents.all()
    intents.message_content = True
    intents.members = True
    intents.guilds = True
    return StoreBot(
        command_directory=Path(__file__).parent / "commands",
        command_prefix="?",
        intents=intents,
        tree_cls=DatabaseCommandTree,
    )


def register_bot_events(bot: StoreBot) -> None:
    """Register gateway callbacks separately from constructing the client."""

    @bot.event
    async def on_ready() -> None:
        logger.info("Logged on as %s", bot.user)
        await bot.initialize_once()

    @bot.event
    async def on_app_command_completion(
        interaction: Interaction,
        command: app_commands.Command[Any, ..., Any],
    ) -> None:
        member = interaction.user
        guild = interaction.guild
        await LogCommandInvocation(
            user_id=member.id,
            command_name=f"/{command.qualified_name}",
            guild_id=interaction.guild_id,
            category_id=getattr(interaction.channel, "category_id", None),
            channel_id=interaction.channel_id,
            has_mt_submitter_role=(
                isinstance(member, Member)
                and guild is not None
                and isMTSubmitter(guild, member)
            ),
            has_mt_store_role=(
                isinstance(member, Member)
                and guild is not None
                and isMTStore(guild, member)
            ),
        )

    @bot.event
    async def on_guild_join(guild: Guild) -> None:
        messages = [
            "Thank you for adding me to your server! Here's my notes from installation:",
            *await NewStoreRegistration(bot, guild),
        ]
        if guild.owner:
            await guild.owner.send("\n".join(messages))
        if await paid_users.UpdateStores():
            messages.append("- Stores check has been updated")
        else:
            messages.append("- Stores check has failed")
        messages.insert(0, f"New guild joined: {guild.name}")
        await MessageUser(bot, "\n".join(messages), PHILID)
