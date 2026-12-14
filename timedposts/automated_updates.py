from datetime import timedelta

from discord import CategoryChannel, ForumChannel
from discord.abc import PrivateChannel
from discord.ext import commands

from custom_errors import KnownError
from data.automated_updates_data import GetDataChannels
from output_builder import BuildTableOutput
from services.date_functions import BuildDateRange
from services.metagame_services import GetWholeMetagame
from tuple_conversions import MetagameResult


def BuildWeeklyMetagameChanges(
    current: list[MetagameResult], previous: list[MetagameResult]
) -> list[tuple[str, str, str, str, str]]:
    current_by_archetype = {row.archetype_played: row for row in current}
    previous_by_archetype = {row.archetype_played: row for row in previous}
    archetypes = current_by_archetype.keys() | previous_by_archetype.keys()

    def pct(value: float) -> str:
        return f"{value:.2f}"

    def delta(value: float) -> str:
        return f"{value:+.2f}"

    rows = []
    for archetype in archetypes:
        current_row = current_by_archetype.get(archetype)
        previous_row = previous_by_archetype.get(archetype)
        current_meta = current_row.metagame_percent if current_row else 0.0
        previous_meta = previous_row.metagame_percent if previous_row else 0.0
        current_win = pct(current_row.win_percent) if current_row else "N/A"
        win_change = (
            delta(current_row.win_percent - previous_row.win_percent)
            if current_row and previous_row
            else "N/A"
        )
        rows.append(
            (
                archetype,
                pct(current_meta),
                current_win,
                delta(current_meta - previous_meta),
                win_change,
            )
        )

    rows.sort(key=lambda row: (-float(row[1]), row[0].casefold()))
    return rows


async def UpdateDataGuild(bot: commands.Bot):
    target_channels = await GetDataChannels()
    for data_channel in target_channels:
        channel = bot.get_channel(data_channel.channel_id)
        if not channel or isinstance(
            channel, (ForumChannel, CategoryChannel, PrivateChannel)
        ):
            raise KnownError("Cannot send a message to this channel")
        date_start, date_end = BuildDateRange("", "")
        current = await GetWholeMetagame(
            data_channel.game_id,
            data_channel.format_id,
            date_start,
            date_end,
            minimum_metagame_percent=0,
        )
        previous_start = date_start - timedelta(days=7)
        previous_end = date_end - timedelta(days=7)
        previous = await GetWholeMetagame(
            data_channel.game_id,
            data_channel.format_id,
            previous_start,
            previous_end,
            minimum_metagame_percent=0,
        )
        data = BuildWeeklyMetagameChanges(current, previous)
        if data:
            title = (
                f"Metagame from {date_start} to {date_end} "
                "(weekly change vs. prior 8-week window; deltas in percentage points)"
            )
            headers = [
                "Deck Archetype",
                "Meta %",
                "Win %",
                "Meta Δ (pp)",
                "Win Δ (pp)",
            ]
            output = BuildTableOutput(title, headers, data)
            for message in output:
                await channel.send(message)
