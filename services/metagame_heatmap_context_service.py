from datetime import date

from custom_errors import KnownError
from data.metagame_heatmap_data import GetMetagameHeatmap, MetagameHeatmapRow
from tuple_conversions import InteractionObjects


async def GetMetagameHeatmapForContext(
    objects: InteractionObjects,
    is_data_guild: bool,
    start_date: date,
    end_date: date,
) -> list[MetagameHeatmapRow]:
    """Resolve the mapped data scope and fetch its heatmap rows."""
    if not objects.game or not objects.format:
        raise KnownError(
            "This channel is not set up with a game or format to view a metagame."
        )

    if is_data_guild:
        scope, scope_id = "data", None
    elif objects.store:
        scope, scope_id = "store", objects.store.discord_id
    elif objects.hub:
        scope, scope_id = "hub", objects.hub.discord_id
    else:
        raise KnownError(
            "This channel is not set up with a store or hub to view a metagame."
        )

    return await GetMetagameHeatmap(
        objects.game.id,
        objects.format.id,
        start_date,
        end_date,
        scope,
        scope_id,
    )
