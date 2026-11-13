import logging

from data.event_data import GetEvent
from services.one_event_details import OneEventDetails
from discord.ext import commands
from data.archetype_data import GetUnknownArchetypes, UnknownArchetypes
from data.automated_events_data import StaleEvents, ThreeDayOldEvents
from data.event_data import CompleteEvent
from discord_messages import MessageChannel
from services.date_functions import GetDaysAgo, GetToday
from output_builder import BuildTableOutput
from discord_messages import MessageUser
from custom_errors import KnownError
from settings import PHILID

logger = logging.getLogger(__name__)


async def _NotifyUnknownArchetypes(
    bot: commands.Bot,
    event: StaleEvents,
    needed_archetypes: list[UnknownArchetypes],
) -> None:
    output = BuildTableOutput(
        "We need your help with these archetypes!",
        ["Date", "Event Name", "Player Name"],
        needed_archetypes,
    )
    for index, chunk in enumerate(output):
        message = chunk
        if index == len(output) - 1:
            message = (
                chunk[:1940]
                + "\nTo submit an archetype, use the command `/submit archetype`"
            )
        await MessageChannel(bot, message, event.discord_id, event.channel_id)


async def _NotifyCompletedEvent(bot: commands.Bot, event: StaleEvents) -> None:
    real_event = await GetEvent(event.event_id)
    if real_event is None:
        raise KnownError(f"Cannot find event. ID: {event.event_id}")

    table = await OneEventDetails(real_event)
    output = BuildTableOutput(table.title, table.headers, table.data)
    for message in output:
        await MessageChannel(bot, message, event.discord_id, event.channel_id)


async def _ReportEventCheckFailure(
    bot: commands.Bot, event: StaleEvents, error: Exception
) -> None:
    logger.error(
        "Automated event check failed for event %s",
        event.event_id,
        exc_info=(type(error), error, error.__traceback__),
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


async def EventCheck(bot: commands.Bot) -> None:
    events = await ThreeDayOldEvents()

    for event in events:
        try:
            await CompleteEvent(event.event_id)

            end_date = GetToday()
            start_date = GetDaysAgo(end_date, 3)

            needed_archetypes = await GetUnknownArchetypes(
                event.discord_id, event.game_id, event.format_id, start_date, end_date
            )
            if len(needed_archetypes) > 0:
                await _NotifyUnknownArchetypes(bot, event, needed_archetypes)
            elif not event.is_complete:
                await _NotifyCompletedEvent(bot, event)
        except Exception as error:
            await _ReportEventCheckFailure(bot, event, error)
