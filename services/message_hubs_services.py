import logging

from custom_errors import KnownError
from data.data_hubs_data import GetAllHubs
from discord_messages import MessageChannel, MessageUser
from tuple_conversions import Event
from discord.ext import commands
from settings import PHILID, BOTGUILDID, ERRORCHANNELID

logger = logging.getLogger(__name__)


async def MessageHubs(
    bot: commands.Bot,
    event: Event,
    message: str = "",
) -> None:
    """Notify each relevant hub about a new event."""
    try:
        hubs = await GetAllHubs(event)
    except KnownError as error:
        logger.debug("No hubs to notify for event %s: %s", event.id, error)
        return

    for hub in hubs:
        try:
            await MessageChannel(bot, message, hub.discord_id, hub.channel_id)
        except Exception as error:
            logger.exception(
                "Unable to notify hub %s about event %s",
                hub.discord_id,
                event.id,
            )
            await MessageChannel(bot, str(error), BOTGUILDID, ERRORCHANNELID)
            await MessageUser(
                bot, f"Error messaging hub {hub.discord_id}: {error}", PHILID
            )