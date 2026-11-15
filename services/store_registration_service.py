import logging

from discord import Guild
from discord.ext import commands

from custom_errors import KnownError
from data.discord_data import AddDiscord
from data.store_data import AddStore
from discord_messages import MessageUser
from services.input_services import ConvertInput
from services.store_channel_mapping_service import (
    MapCategoriesAndChannels,
    MatchFormat,
    MatchGame,
)
from services.store_role_service import AssignStoreOwnerRoleInBotGuild, CreateRole
from settings import PHILID
from tuple_conversions import MTBRoles

logger = logging.getLogger(__name__)


async def NewStoreRegistration(bot: commands.Bot, guild: Guild) -> list[str]:
    """Register a new store and configure its guild roles and mappings."""
    output: list[str] = []
    try:
        logger.info("Adding Discord %s to the database", guild.id)
        await AddDiscordToDatabase(guild)
        output.append("- Discord added to database")

        logger.info("Adding store %s to the database", guild.id)
        await AddStoreToDatabase(guild)
        output.append("- Store added to database")

        logger.info("Mapping categories and channels for guild %s", guild.id)
        mapping_message, mapping_success = await MapCategoriesAndChannels(guild)
        if mapping_success:
            output.append("- Categories and channels automapped:")
        else:
            output.append("- No categories or channels automapped")
        output += mapping_message

        logger.info("Creating and assigning store role for guild %s", guild.id)
        output += await CreateRole(guild, MTBRoles.MTStore.name)

        logger.info("Creating and assigning submitter role for guild %s", guild.id)
        output += await CreateRole(guild, MTBRoles.MTSubmitter.name)

        logger.info("Assigning Store Owner role for guild %s", guild.id)
        owner = guild.owner
        if owner is None:
            raise KnownError("No owner found")
        output.append(await AssignStoreOwnerRoleInBotGuild(bot, owner.id))
        return output
    except Exception:
        logger.exception("Store registration failed for guild %s", guild.id)
        await MessageUser(
            bot,
            f"Issue with new store registration for guild {guild.id}. "
            "Check the application logs.",
            PHILID,
        )
        return [
            "Store registration could not be completed. "
            "Please contact the bot owner."
        ]


async def AddDiscordToDatabase(guild: Guild) -> str:
    """Add a Discord guild to the database."""
    owner_name = ConvertInput(guild.owner.name) if guild.owner else "Unknown"
    owner_id = guild.owner_id if guild.owner_id else 0
    discord_id = await AddDiscord(guild.id, guild.name, owner_id, owner_name)
    if discord_id is None:
        raise KnownError(f"Unable to add discord: {guild.id}")
    return "Done"


async def AddStoreToDatabase(guild: Guild) -> int:
    """Add a store record for a Discord guild."""
    store = await AddStore(guild.id)
    if store is None:
        raise KnownError(f"Unable to add store: {guild.id}")
    return store
