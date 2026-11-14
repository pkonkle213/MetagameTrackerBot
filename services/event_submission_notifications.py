from discord import Interaction
from discord.ext import commands

from discord_messages import MessageChannel
from services.message_hubs_services import MessageHubs
from tuple_conversions import Event, Store


async def NotifyNewEventSubmission(
    bot: commands.Bot,
    interaction: Interaction,
    store: Store,
    event: Event,
) -> None:
    """Notify a store and its connected hubs after a new event submission."""
    store_message = (
        f"New data for {event.event_date.strftime('%B %-d')}'s "
        f"{event.event_name} event has been submitted! Use the "
        "`/submit archetype` command to input an archetype!"
    )
    event_date = event.event_date.strftime("%B %d")
    hub_message = (
        f"New event submitted for {store.store_name}: "
        f"{event.event_name} ({event_date}). Waiting for archetypes..."
    )
    await MessageChannel(
        bot,
        store_message,
        interaction.guild_id,
        interaction.channel_id,
    )
    await MessageHubs(bot, event, hub_message)
