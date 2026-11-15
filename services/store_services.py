from dataclasses import dataclass

from discord.ui import View
from discord import Interaction
from discord.ext import commands
from custom_errors import KnownError
from data.hubs_data import UpdateHub
from data.store_data import UpdateStore, UpdateApprovedHubs
from input_modals.store_profile_update import StoreProfileModal
from input_modals.hub_profile_update import (
    HubProfileContinuationView,
    HubProfileModal,
)
from services.store_registration_service import (
    AddDiscordToDatabase,
    AddStoreToDatabase,
    AssignStoreOwnerRoleInBotGuild,
    CreateRole,
    MapCategoriesAndChannels,
    MatchFormat,
    MatchGame,
    NewStoreRegistration,
)
from tuple_conversions import Format, Game, Hub, Store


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
    guild = submitted_interaction.guild
    owner = guild.owner
    if (
        await UpdateStore(
            store,
            modal.submitted_store_name,
            modal.submitted_store_address,
            modal.submitted_melee_id,
            modal.submitted_melee_secret,
            guild.name,
            guild.owner_id,
            owner.name,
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
    guild = interaction.guild
    owner = guild.owner
    if (
        await UpdateHub(
            hub.discord_id,
            hub_name,
            hub_invite,
            guild.name,
            guild.owner_id,
            owner.name,
        )
        is None
    ):
        raise KnownError(f"Unable to update hub: {hub.discord_id}")


__all__ = [
    "ProfileUpdateResult",
    "UpdateDetails",
    "NewStoreRegistration",
    "AddDiscordToDatabase",
    "AddStoreToDatabase",
    "AssignStoreOwnerRoleInBotGuild",
    "CreateRole",
    "MapCategoriesAndChannels",
    "MatchFormat",
    "MatchGame",
]
