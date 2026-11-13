"""Discord application-command synchronization."""

import logging

import discord
from discord.ext import commands

logger = logging.getLogger(__name__)


async def sync_commands(bot: commands.Bot, development_guild_id: int) -> None:
    """Sync guild-scoped commands and global commands independently."""
    try:
        guild_commands = await bot.tree.sync(
            guild=discord.Object(id=development_guild_id)
        )
        logger.info(
            "Synced %d command(s) to development guild %s",
            len(guild_commands),
            development_guild_id,
        )
    except Exception:
        logger.exception(
            "Unable to sync commands to development guild %s",
            development_guild_id,
        )

    try:
        global_commands = await bot.tree.sync()
        logger.info("Synced %d global command(s)", len(global_commands))
    except Exception:
        logger.exception("Unable to sync global commands")
