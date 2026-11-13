import logging
from dataclasses import dataclass

from discord.ui import View
from services.input_services import ConvertInput
from discord_messages import MessageUser
from discord import CategoryChannel, Forbidden, Guild, Interaction, NotFound, utils
from discord.ext import commands
from custom_errors import KnownError
from data.formats_data import AddFormatMap, GetFormatsByGameId
from data.games_data import AddGameMap
from data.store_data import (
    AddStore,
    UpdateStore,
    AddDiscord,
    UpdateHub,
    UpdateApprovedHubs,
)
from input_modals.store_profile_update import StoreProfileModal
from input_modals.hub_profile_update import (
    HubProfileContinuationView,
    HubProfileModal,
)
from services.game_mapper_services import GetGameOptions
from settings import BOTGUILDID, PHILID
from tuple_conversions import Format, Game, Hub, MTBRoles, Store

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ProfileUpdateResult:
    interaction: Interaction
    message: str
    view: View | None = None


async def UpdateDetails(
    bot: commands.Bot, interaction: Interaction
) -> ProfileUpdateResult:
    """Update the registered store and/or hub profile."""
    objects = interaction.extras.get("db_object")
    if not objects or (not objects.store and not objects.hub):
        raise KnownError("No registered discord found")

    active_interaction = interaction
    if objects.store:
        active_interaction = await _update_store_profile(
            bot,
            interaction,
            objects.store,
            objects.game,
            objects.format,
        )

    if objects.hub:
        if objects.store:
            return ProfileUpdateResult(
                active_interaction,
                "Store profile updated. Continue to update the hub profile.",
                HubProfileContinuationView(bot, objects.hub, _SaveHubProfile),
            )
        return await _UpdateHubProfile(bot, active_interaction, objects.hub)

    return ProfileUpdateResult(active_interaction, "Discord profile updated!")


async def _update_store_profile(
    bot: commands.Bot,
    interaction: Interaction,
    store: Store,
    game: Game | None,
    format: Format | None,
) -> Interaction:
    modal = await StoreProfileModal.create(bot, store, game, format)
    await interaction.response.send_modal(modal)
    await modal.wait()

    if not modal.is_submitted:
        raise KnownError("Modal not submitted correctly")

    submitted_interaction = modal.new_interaction
    if (
        await UpdateStore(
            submitted_interaction,
            store,
            modal.submitted_store_name,
            modal.submitted_store_address,
            modal.submitted_melee_id,
            modal.submitted_melee_secret,
        )
        is None
    ):
        raise KnownError(f"Unable to update store: {store.discord_id}")

    if not await UpdateApprovedHubs(
        store, game, format, modal.submitted_hubs
    ):
        raise KnownError("Unable to update approved hubs")

    return submitted_interaction


async def _UpdateHubProfile(
    bot: commands.Bot, interaction: Interaction, hub: Hub
) -> ProfileUpdateResult:
    modal = HubProfileModal(bot, hub)
    await interaction.response.send_modal(modal)
    await modal.wait()

    if not modal.is_submitted:
        raise KnownError("Modal not submitted correctly")

    submitted_interaction = modal.new_interaction
    await _SaveHubProfile(
        submitted_interaction,
        hub,
        modal.submitted_hub_name,
        modal.submitted_hub_invite,
    )
    return ProfileUpdateResult(submitted_interaction, "Discord profile updated!")


async def _SaveHubProfile(
    interaction: Interaction,
    hub: Hub,
    hub_name: str,
    hub_invite: str | None,
) -> None:
    if await UpdateHub(interaction, hub.discord_id, hub_name, hub_invite) is None:
        raise KnownError(f"Unable to update hub: {hub.discord_id}")


async def NewStoreRegistration(bot: commands.Bot, guild: Guild) -> list[str]:
    """Goes through steps to register a new store and automap categories and channels"""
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
            output += mapping_message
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
    """Adds the discord to the database"""
    guild_name = ConvertInput(guild.name)
    owner_name = ConvertInput(guild.owner.name) if guild.owner else "Unknown"
    owner_id = guild.owner_id if guild.owner_id else 0
    discord_id = await AddDiscord(guild.id, guild.name, owner_id, owner_name)
    if discord_id is None:
        raise KnownError(f"Unable to add discord: {guild.id}")
    return "Done"


async def AddStoreToDatabase(guild: Guild) -> int:
    """Adds the store to the database"""
    store = await AddStore(guild.id)
    if store is None:
        raise KnownError(f"Unable to add store: {guild.id}")
    return store


def MatchGame(category_name: str, games: list[Game]) -> Game | None:
    """Matches the category name to a game"""
    for game in games:
        if game.game_name.lower() in category_name.lower():
            return game


def MatchFormat(channel_name: str, formats: list[Format]) -> Format | None:
    """Matches the channel name to a format"""
    for format in formats:
        logger.debug(
            "Checking format %s against channel %s",
            format.format_name.lower(),
            channel_name.lower(),
        )
        if format.format_name.lower() in channel_name.lower():
            return format


async def _map_category_and_channels(
    guild_id: int,
    category: CategoryChannel,
    games: list[Game],
) -> tuple[list[str], bool]:
    output: list[str] = []
    mapping = False
    game = MatchGame(category.name, games)
    if game is None:
        return output, mapping

    if await AddGameMap(guild_id, game.id, category.id):
        mapping = True
        output.append(
            f"Game: {game.game_name.title()}, Category: {category.name} ({category.id})"
        )

    formats = await GetFormatsByGameId(game)
    if formats:
        for channel in category.channels:
            format = MatchFormat(channel.name, formats)
            if format is None:
                continue

            if await AddFormatMap(guild_id, format.id, channel.id):
                mapping = True
                output.append(
                    f"Format: {format.format_name.title()}, "
                    f"Channel: {channel.name} ({channel.id})"
                )

    return output, mapping


async def MapCategoriesAndChannels(guild: Guild) -> tuple[list[str], bool]:
    """Sequentially maps the categories and channels in the guild"""
    try:
        output: list[str] = []
        mapping = False
        games = await GetGameOptions()
        if games is None:
            raise KnownError("No games found to automap")

        for category in guild.categories:
            category_output, category_mapped = await _map_category_and_channels(
                guild.id, category, games
            )
            output.extend(category_output)
            mapping = mapping or category_mapped

        return output, mapping
    except Exception:
        logger.exception(
            "Unable to automap categories and channels for guild %s", guild.id
        )
        return [
            "Automapping failed; please map categories and channels manually."
        ], False


async def CreateRole(guild: Guild, role_name: str) -> list[str]:
    """Creates the role and assigns it to the owner"""
    owner = guild.owner
    if owner is None:
        raise KnownError("No owner found")
    mtsubmitter_role = utils.get(guild.roles, name=role_name)

    output: list[str] = []
    if mtsubmitter_role is None:
        try:
            mtsubmitter_role = await guild.create_role(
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
        await owner.add_roles(mtsubmitter_role)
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
    """Assigns the Store Owner role to the owner in the bot guild"""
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
    store_owner_role = utils.find(lambda r: r.name == "Store Owners", bot_guild.roles)
    if store_owner_role is None:
        return "Store Owner role not assigned: the role is missing from the bot guild."

    try:
        await user.add_roles(store_owner_role)
    except Forbidden:
        logger.exception("Unable to assign Store Owner role to owner %s", owner_id)
        return "Store Owner role could not be assigned; check the bot's role permissions."
    return "If owner is in the bot's guild, they've been assigned the Store Owner role."
