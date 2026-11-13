from tuple_conversions import League
from services.date_functions import ConvertToDate
from services.command_error_service import KnownError
from data.league_data import UpdateLeague, InsertLeague, GetLeague
from data.hub_leagues_data import GetAllowedStores, UpdateAssociatedStores
from tuple_conversions import Store, Game, Format, Hub
from datetime import date


def ValidateLeagueInput(
    start_date: str, end_date: str, top_cut: str
) -> tuple[date, date, int]:
    try:
        date_start = ConvertToDate(start_date.strip())
        date_end = ConvertToDate(end_date.strip())
        top_cut_num = int(top_cut)
    except (KnownError, ValueError) as error:
        raise KnownError(
            "Error creating league. Please ensure all fields are filled out with the correct formatting."
        ) from error

    if date_start > date_end:
        raise KnownError("Start date must be before end date")

    return date_start, date_end, top_cut_num


async def GetAllowedStoresForLeague(
    hub: Hub, game: Game, format: Format
) -> list[Store]:
    stores = await GetAllowedStores(hub, game, format)
    if not stores:
        raise KnownError("No supported stores found")
    return stores


async def SaveAssociatedStores(league_id: int, store_ids: list[int]) -> None:
    if not await UpdateAssociatedStores(league_id, store_ids):
        raise KnownError("Unable to update associated stores")


async def CreateLeagueInput(
    discord_id: int,
    game: Game,
    format: Format,
    league_name: str,
    start_date: str,
    end_date: str,
    top_cut: str,
    description: str,
    user_id: int,
) -> League:
    date_start, date_end, top_cut_num = ValidateLeagueInput(
        start_date, end_date, top_cut
    )
    league_id = await InsertLeague(
        league_name,
        description,
        date_start,
        date_end,
        top_cut_num,
        discord_id,
        game.id,
        format.id,
        user_id,
    )
    if league_id is None:
        raise KnownError("Unable to create league")

    league = await GetLeague(league_id)
    if league is None:
        raise KnownError("No league found with that id")

    return league


async def UpdateLeagueInput(
    league_id: int,
    league_name: str,
    start_date: str,
    end_date: str,
    top_cut: str,
    description: str,
    user_id: int,
) -> League:
    """Validates input and updates a league"""
    date_start, date_end, top_cut_num = ValidateLeagueInput(
        start_date, end_date, top_cut
    )
    updated_league_id = await UpdateLeague(
        league_id, league_name, description, date_start, date_end, top_cut_num, user_id
    )
    if updated_league_id is None:
        raise KnownError("Unable to update league")

    league = await GetLeague(updated_league_id)
    if league is None:
        raise KnownError("No league found with that id")
    return league
