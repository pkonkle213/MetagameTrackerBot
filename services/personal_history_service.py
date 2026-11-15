from collections.abc import Awaitable, Callable

from custom_errors import KnownError
from data.personal_history_data import (
    GetHubPairingsHistory,
    GetHubStandingsHistory,
    GetStorePairingsHistory,
    GetStoreStandingsHistory,
)
from psycopg.rows import TupleRow
from services.date_functions import BuildDateRange
from services.personal_history_presentation_service import (
    _BuildPersonalHistoryOutput,
)
from tuple_conversions import InteractionObjects

HistoryQuery = Callable[..., Awaitable[list[TupleRow]]]


async def _get_personal_history(
    user_id: int,
    start_date: str,
    end_date: str,
    objects: InteractionObjects | None,
    headers: list[str],
    store_query: HistoryQuery,
    hub_query: HistoryQuery,
) -> list[str]:
    if not objects or (not objects.store and not objects.hub):
        raise KnownError("No store or hub found")

    date_start, date_end = BuildDateRange(start_date, end_date, objects.format)
    if not objects.format:
        headers.insert(1, "Format")
    if not objects.game:
        headers.insert(1, "Game")
    if objects.hub and not objects.region:
        headers.insert(1, "Region")

    if objects.store:
        data = await store_query(
            user_id,
            objects.store,
            objects.game,
            objects.format,
            date_start,
            date_end,
        )
    else:
        data = await hub_query(
            user_id,
            objects.hub,
            objects.region,
            objects.game,
            objects.format,
            date_start,
            date_end,
        )
    return _BuildPersonalHistoryOutput(objects, headers, data)


async def GetPersonalStandingsHistory(
    user_id: int,
    start_date: str,
    end_date: str,
    objects: InteractionObjects | None,
) -> list[str]:
    """Gets the personal standings history for the user."""
    return await _get_personal_history(
        user_id,
        start_date,
        end_date,
        objects,
        ["Date", "Archetype", "Wins", "Losses", "Draws"],
        GetStoreStandingsHistory,
        GetHubStandingsHistory,
    )


async def GetPersonalPairingsHistory(
    user_id: int,
    start_date: str,
    end_date: str,
    objects: InteractionObjects | None,
) -> list[str]:
    """Gets the personal pairings history for the user."""
    return await _get_personal_history(
        user_id,
        start_date,
        end_date,
        objects,
        ["Date", "Round", "Your Archetype", "Opponent's Archetype", "Result"],
        GetStorePairingsHistory,
        GetHubPairingsHistory,
    )
