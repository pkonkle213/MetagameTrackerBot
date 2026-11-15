import logging

from discord import Forbidden, Guild, NotFound, utils
from discord.ext import commands

from custom_errors import KnownError
from data.store_data import AddDiscord, AddStore
from discord_messages import MessageUser
from services.input_services import ConvertInput
from services.store_channel_mapping_service import (
    MapCategoriesAndChannels,
    MatchFormat,
    MatchGame,
)
from settings import BOTGUILDID, PHILID
from tuple_conversions import MTBRoles, Store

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


async def CreateRole(guild: Guild, role_name: str) -> list[str]:
    """Create a role and assign it to the guild owner."""
    owner = guild.owner
    if owner is None:
        raise KnownError("No owner found")
    role = utils.get(guild.roles, name=role_name)

    output: list[str] = []
    if role is None:
        try:
            role = await guild.create_role(
                name=role_name,
                reason="Automatic role creation on join",
            )
            output.append(f"- {role_name} role created.")
        except Exception:
            logger.exception("Unable to create role %s in guild %s", role_name, guild.id)
            output.append(
                f"- Unable to create {role_name} role. Please create and assign manually."
            )

    try:
        await owner.add_roles(role)
        output.append(f"- {role_name} role assigned to owner.")
        return output
    except Exception:
        logger.exception(
            "Unable to assign role %s to owner in guild %s", role_name, guild.id
        )
        output.append(
            f"- {role_name} role unable to be assigned to owner. Please assign manually."
        )
        return output


async def AssignStoreOwnerRoleInBotGuild(bot: commands.Bot, owner_id: int) -> str:
    """Assign the Store Owner role to the owner in the bot guild."""
    bot_guild = bot.get_guild(BOTGUILDID)
    if bot_guild is None:
        return "Store Owner role not assigned: bot guild is unavailable."

    try:
        user = await bot_guild.fetch_member(owner_id)
    except NotFound:
        return "Store Owner role not assigned: owner is not in the bot guild."
    except Forbidden:
        logger.exception("Unable to check whether owner %s is in the bot guild", owner_id)
        return "Store Owner role not assigned: bot cannot access the owner."

    if user is None:
        return "Store Owner role not assigned: owner is not in the bot guild."
    store_owner_role = utils.find(lambda role: role.name == "Store Owners", bot_guild.roles)
    if store_owner_role is None:
        return "Store Owner role not assigned: the role is missing from the bot guild."

    try:
        await user.add_roles(store_owner_role)
    except Forbidden:
        logger.exception("Unable to assign Store Owner role to owner %s", owner_id)
        return "Store Owner role could not be assigned; check the bot's role permissions."
    return "If owner is in the bot's guild, they've been assigned the Store Owner role."
