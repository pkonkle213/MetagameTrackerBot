import logging

from data.event_data import GetEvent
from services.one_event_details import OneEventDetails
from discord.ext import commands
from data.archetype_data import GetUnknownArchetypes
from data.automated_events_data import ThreeDayOldEvents
from data.event_data import CompleteEvent
from discord_messages import MessageChannel
from services.date_functions import GetDaysAgo, GetToday
from output_builder import BuildTableOutput
from discord_messages import MessageUser
from custom_errors import KnownError
from settings import PHILID

logger = logging.getLogger(__name__)


async def EventCheck(bot: commands.Bot) -> None:
    # Find events exactly 3 days old
    events = await ThreeDayOldEvents()

    # Loop through channels, see what archetypes are missing, and send the appropriate message to the appropriate channel
    for event in events:
        try:
            # Mark event as complete
            await CompleteEvent(event.event_id)

            # Get all unknown archetypes
            end_date = GetToday()
            start_date = GetDaysAgo(end_date, 3)

            needed_archetypes = await GetUnknownArchetypes(
                event.discord_id, event.game_id, event.format_id, start_date, end_date
            )
            if len(needed_archetypes) > 0:
                output = BuildTableOutput(
                    "We need your help with these archetypes!",
                    ["Date", "Event Name", "Player Name"],
                    needed_archetypes,
                )
                for index, chunk in enumerate(output):
                    if index != len(output) - 1:
                        await MessageChannel(
                            bot, chunk, event.discord_id, event.channel_id
                        )
                    else:
                        final_message = (
                            chunk[:1940]
                            + "\nTo submit an archetype, use the command `/submit archetype`"
                        )
                        await MessageChannel(
                            bot, final_message, event.discord_id, event.channel_id
                        )
            elif not event.is_complete:
                real_event = await GetEvent(event.event_id)
                if real_event is None:
                    raise KnownError(f"Cannot find event. ID: {event.event_id}")
                table = await OneEventDetails(real_event)
                output = BuildTableOutput(table.title, table.headers, table.data)
                # Message the newly completed event's details
                for message in output:
                    await MessageChannel(
                        bot, message, event.discord_id, event.channel_id
                    )
        except Exception:
            logger.exception(
                "Automated event check failed for event %s", event.event_id
            )
            try:
                await MessageUser(
                    bot,
                    f"Automated event check failed for event {event.event_id}. "
                    "Check the bot logs for details.",
                    PHILID,
                )
            except Exception:
                logger.exception(
                    "Unable to notify owner about event check failure for event %s",
                    event.event_id,
                )
