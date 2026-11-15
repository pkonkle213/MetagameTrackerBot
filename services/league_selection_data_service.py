from custom_errors import KnownError
from data.league_data import GetLeagues
from tuple_conversions import InteractionObjects, League


async def GetLeaguesForContext(
    objects: InteractionObjects | None,
) -> list[League]:
    """Find leagues for the store or hub selected by the interaction context."""
    if (
        not objects
        or (not objects.hub and not objects.store)
        or not objects.game
        or not objects.format
    ):
        raise KnownError(
            "No store, game, or format found. Leagues must be created in a format mapped channel"
        )

    discord_id = (
        objects.store.discord_id if objects.store else objects.hub.discord_id
    )
    leagues = await GetLeagues(discord_id, objects.game.id, objects.format.id)
    if not leagues:
        raise KnownError("No leagues found")
    return leagues
