from psycopg.errors import UniqueViolation

from custom_errors import KnownError
from data.update_player_names_data import (
    UpdatePlayerNameInArchetypes,
    UpdatePlayerNamesInPairings,
    UpdatePlayerNamesInStandings,
)
from tuple_conversions import Format, Game, Store


async def UpdatePlayerNames(
    store: Store,
    game: Game,
    format: Format,
    old_name: str,
    new_name: str,
) -> None:
    try:
        standings = await UpdatePlayerNamesInStandings(
            store, game, format, old_name, new_name
        )
    except UniqueViolation as error:
        raise KnownError(
            f"Unable to update player names in standings: `{old_name}` to `{new_name}`"
        ) from error

    try:
        pairings = await UpdatePlayerNamesInPairings(
            store, game, format, old_name, new_name
        )
    except UniqueViolation as error:
        raise KnownError(
            f"Unable to update player names in pairings: `{old_name}` to `{new_name}`"
        ) from error

    if not standings and not pairings:
        raise KnownError(f"Unable to update player names: `{old_name}` to `{new_name}`")

    try:
        await UpdatePlayerNameInArchetypes(
            store, game, format, old_name, new_name
        )
    except UniqueViolation as error:
        raise KnownError(
            f"Unable to update player names in archetypes: `{old_name}` to `{new_name}`"
        ) from error
