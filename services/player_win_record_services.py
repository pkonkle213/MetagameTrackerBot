from tuple_conversions import InteractionObjects
from data.player_data import GetStats
from services.date_functions import BuildDateRange, FormatDateRange
from custom_errors import KnownError


async def PlayRecord(
    start_date: str, end_date: str, objects: InteractionObjects | None, user_id: int
):
    if not objects or not objects.store or not objects.game:
        raise KnownError("No store or game found")
    date_start, date_end = BuildDateRange(start_date, end_date, objects.format)
    display_start, display_end = FormatDateRange(date_start, date_end)
    data = await GetStats(
        objects.store.discord_id,
        objects.game,
        objects.format,
        user_id,
        date_start,
        date_end,
    )
    title = f"Your Results From {display_start} To {display_end}"
    header = ["Archetype Name", "Wins", "Losses", "Draws", "Win %"]
    if not objects.format:
        header.insert(0, "Format")
    return (data, title, header)
