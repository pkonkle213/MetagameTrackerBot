from discord import Interaction
from discord.ext import commands

import settings
from custom_errors import KnownError
from data.map_claim_feed_data import GetArchetypeFeed
from data.formats_data import GetFormatMapByEvent
from discord_messages import MessageChannel
from services.event_reporting_progress_service import CheckEventPercentage
from services.message_hubs_services import MessageHubs
from tuple_conversions import Event, PlayerArchetype, Store


async def NotifyArchetypeSubmission(
    bot: commands.Bot,
    interaction: Interaction,
    event: Event,
    archetypes: list[PlayerArchetype],
    store: Store | None,
    moxfield_error: str,
) -> Event:
    submission_label = "archetype" if len(archetypes) == 1 else "archetypes"
    private_output = (
        f"Thank you for submitting {submission_label} for {event.event_name}!"
        + moxfield_error
    )
    await interaction.followup.send(private_output, ephemeral=True)
    await MessageStoreFeed(bot, BuildMessage(interaction, event, archetypes), event)

    return await _notify_event_progress(bot, interaction, event)


async def _notify_event_progress(
    bot: commands.Bot, interaction: Interaction, event: Event
) -> Event:
    public_output, full_event_messages, updates_counted = await CheckEventPercentage(event)
    if updates_counted:
        event = event._replace(last_update=event.last_update + updates_counted)
    format_map = await GetFormatMapByEvent(event)
    if format_map is None:
        raise KnownError(f"Unable to find format map for event: {event.id}")
    mapped_channel = format_map.channel_id

    if public_output:
        await MessageChannel(bot, public_output, event.discord_id, mapped_channel)

    if full_event_messages:
        for message in full_event_messages:
            await MessageChannel(bot, message, interaction.guild_id, mapped_channel)
            await MessageHubs(bot, event, f"```{event.event_name} - " + message[3:])
    return event


async def MessageStoreFeed(bot: commands.Bot, message: str, event: Event) -> None:
    """Message the store feed channel specific to the game."""
    channel_id = await GetArchetypeFeed(event.discord_id, event.game_id)

    if channel_id is None:
        await MessageChannel(bot, message, settings.BOTGUILDID, settings.CLAIMCHANNEL)
        return

    await MessageChannel(bot, message, event.discord_id, channel_id)


def BuildMessage(
    interaction: Interaction, event: Event, archetypes: list[PlayerArchetype]
) -> str:
    message_parts = ["```"]
    message_parts.append(
        f"Submitter Username: {interaction.user.display_name} ({interaction.user.id})"
    )
    for archetype in archetypes:
        message_parts.append(f"Archetype submitted: {archetype.archetype_played}")
        message_parts.append(f"For player name: {archetype.player_name}")
    message_parts.append(f"For event name: {event.event_name}")
    message_parts.append(
        f"From Discord: {interaction.guild.name} ({interaction.guild.id})"
    )
    message_parts.append("```")
    return "\n".join(message_parts)
