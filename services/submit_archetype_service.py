from discord import Interaction
from discord.ext import commands

from application.archetype_submission import execute_archetype_submission
from api_calls.moxfield_decklist import GetMoxfieldArchetype
from custom_errors import KnownError
from data.archetype_data import BulkAddArchetypes, PlayerInEvent
from services.ban_word_services import CanSubmitArchetypes, ContainsBadWord
from services.archetype_notification_service import (
    BuildMessage,
    MessageStoreFeed,
    NotifyArchetypeSubmission,
)
from services.event_reporting_progress_service import CheckEventPercentage
from services.one_event_details import OneEventDetails
from tuple_conversions import (
    Event,
    Format,
    Game,
    Hub,
    PlayerArchetype,
    Store,
)

async def Moxfield(
    link: str, event: Event, format: Format, player_name: str
) -> tuple[str, str, bool]:
    try:
        moxfield_archetype = await GetMoxfieldArchetype(
            link, event, format, player_name
        )
        return moxfield_archetype, "", True
    except KnownError:
        return (
            "",
            (" Unable to load the decklist from Moxfield. Please try again later."),
            False,
        )


async def SubmitArchetype(
    bot: commands.Bot,
    interaction: Interaction,
    player_name: str,
    event: Event,
    archetype: str,
    store: Store | None,
    hub: Hub | None,
    game: Game,
    format: Format,
    moxfield_link: str | None,
    is_submitter: bool,
) -> None:
    ValidateArchetypeContext(interaction)
    async def validate_candidate(candidate: str) -> None:
        await ValidateArchetypeSubmission(interaction, event, player_name, candidate)

    async def import_deck(link: str) -> tuple[str, str, bool]:
        return await Moxfield(link, event, format, player_name)

    async def save_candidate(candidate: str) -> None:
        await SaveArchetypeSubmission(
            interaction, event, player_name, candidate, is_submitter
        )

    prepared = await execute_archetype_submission(
        archetype=archetype,
        moxfield_link=moxfield_link,
        validate_candidate=validate_candidate,
        import_deck=import_deck,
        save_candidate=save_candidate,
    )

    await NotifyArchetypeSubmission(
        bot,
        interaction,
        event,
        [
            PlayerArchetype(player_name, archetype_to_save)
            for archetype_to_save in prepared.archetypes
        ],
        store,
        prepared.moxfield_error,
    )


def ValidateArchetypeContext(interaction: Interaction) -> None:
    if interaction.guild is None or interaction.channel is None:
        raise KnownError("Archetypes can only be submitted in a server channel.")


async def ValidateArchetypeSubmission(
    interaction: Interaction, event: Event, player_name: str, archetype: str
) -> None:
    if not await PlayerInEvent(event, player_name):
        raise KnownError(
            f"Player name `{player_name}` not found in event. Please try again."
        )

    if await ContainsBadWord(event.discord_id, archetype):
        raise KnownError("Archetype contains a banned word")

    if not await CanSubmitArchetypes(event.discord_id, interaction.user.id):
        raise KnownError(
            "You have submitted too many archetypes with banned words. "
            "Please contact your store owner to have them submit the archetype."
        )


async def SaveArchetypeSubmission(
    interaction: Interaction,
    event: Event,
    player_name: str,
    archetype: str,
    is_submitter: bool,
) -> None:
    if not archetype:
        return
    await BulkAddArchetypes(
        event,
        [PlayerArchetype(player_name, archetype)],
        interaction.user.id,
        interaction.user.name,
        interaction.guild_id,
        interaction.guild.name if interaction.guild else "",
        is_submitter,
    )


__all__ = [
    "Moxfield",
    "SubmitArchetype",
    "ValidateArchetypeContext",
    "ValidateArchetypeSubmission",
    "SaveArchetypeSubmission",
    "NotifyArchetypeSubmission",
    "MessageStoreFeed",
    "BuildMessage",
    "CheckEventPercentage",
    "OneEventDetails",
]
