from discord import Interaction
from discord.ext import commands

from discord_messages import MessageChannel
from services.event_submission_notification_presentation_service import (
    BuildHubEventSubmissionMessage,
    BuildStoreEventSubmissionMessage,
)
from services.message_hubs_services import MessageHubs
from tuple_conversions import Event, Store


async def NotifyNewEventSubmission(
    bot: commands.Bot,
    interaction: Interaction,
    store: Store,
    event: Event,
) -> None:
    """Notify a store and its connected hubs after a new event submission."""
    await MessageChannel(
        bot,
        BuildStoreEventSubmissionMessage(event),
        interaction.guild_id,
        interaction.channel_id,
    )
    await MessageHubs(bot, event, BuildHubEventSubmissionMessage(store, event))
