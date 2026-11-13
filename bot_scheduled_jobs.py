"""Periodic and calendar-based bot jobs."""

import logging
from datetime import UTC, datetime, time

from discord.ext import commands, tasks
from pytz import timezone

import timedposts.automated_paid_users as paid_users
from discord_messages import MessageUser
from settings import PHILID
from timedposts.automated_check_events import EventCheck
from timedposts.automated_updates import UpdateDataGuild

logger = logging.getLogger(__name__)
EASTERN = timezone("US/Eastern")


async def _report_job_failure(
    bot: commands.Bot, job_name: str, error: Exception
) -> None:
    logger.error(
        "Scheduled job %s failed",
        job_name,
        exc_info=(type(error), error, error.__traceback__),
    )
    try:
        await MessageUser(
            bot,
            f"Scheduled job {job_name} failed. Check the bot logs for details.",
            PHILID,
        )
    except Exception:
        logger.exception("Unable to notify owner about scheduled job %s", job_name)


@tasks.loop(time=time(hour=18, minute=0, tzinfo=EASTERN))
async def find_unknown_archetypes(bot: commands.Bot) -> None:
    """Check for events that are three days old and have unknown archetypes."""
    try:
        await EventCheck(bot)
    except Exception as error:
        await _report_job_failure(bot, "unknown-archetype check", error)


@find_unknown_archetypes.before_loop
async def before_find_unknown_archetypes(bot: commands.Bot) -> None:
    await bot.wait_until_ready()


@tasks.loop(minutes=60)
async def sync_paid_entities(bot: commands.Bot) -> None:
    """Refresh paid-user and paid-server command permissions."""
    try:
        await paid_users.UpdateStores()
        await paid_users.UpdateHubs()
        await paid_users.UpdatePaidUsers()
        await paid_users.UpdatePaidStores()
        await paid_users.UpdatePaidHubs()
    except Exception as error:
        await _report_job_failure(bot, "paid-entity refresh", error)


@sync_paid_entities.before_loop
async def before_sync_paid_entities(bot: commands.Bot) -> None:
    await bot.wait_until_ready()


@tasks.loop(time=time(hour=10, minute=0, tzinfo=EASTERN))
async def update_data_guild(bot: commands.Bot) -> None:
    """Refresh the data guild at 10 AM Eastern every Friday."""
    if datetime.now(UTC).weekday() != 4:
        return
    try:
        await UpdateDataGuild(bot)
    except Exception as error:
        await _report_job_failure(bot, "data-guild update", error)


@update_data_guild.before_loop
async def before_update_data_guild(bot: commands.Bot) -> None:
    await bot.wait_until_ready()


def start_scheduled_jobs(bot: commands.Bot, jobs=None) -> None:
    """Start each configured job once; injectable list keeps this testable."""
    configured_jobs = (
        jobs
        if jobs is not None
        else (find_unknown_archetypes, sync_paid_entities, update_data_guild)
    )
    for job in configured_jobs:
        if not job.is_running():
            job.start(bot)
