from discord import Embed

from data.personal_matchup_data import GetPersonalMatchups
from services.command_error_service import KnownError
from services.date_functions import BuildDateRange
from services.personal_matchups_presentation_service import (
    BuildMatchupsOutput,
    BuildPersonalMatchups,
)
from tuple_conversions import InteractionObjects


async def PersonalMatchups(
    start_date: str, end_date: str, objects: InteractionObjects | None, user_id: int
) -> list[Embed]:
    if not objects or not objects.store or not objects.game or not objects.format:
        raise KnownError("No Store, Game, or Format Found")
    date_start, date_end = BuildDateRange(start_date, end_date, objects.format)

    data = await GetPersonalMatchups(
        user_id,
        objects.store.discord_id,
        objects.game,
        objects.format,
        date_start,
        date_end,
    )

    archetypes = BuildPersonalMatchups(data)
    outputs = BuildMatchupsOutput(archetypes)
    return outputs
