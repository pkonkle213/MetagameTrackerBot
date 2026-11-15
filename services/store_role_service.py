import logging

from discord import Forbidden, Guild, NotFound, utils
from discord.ext import commands

from custom_errors import KnownError
from settings import BOTGUILDID

logger = logging.getLogger(__name__)


async def CreateRole(guild: Guild, role_name: str) -> list[str]:
    """Create a role in a store guild and assign it to the owner."""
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
