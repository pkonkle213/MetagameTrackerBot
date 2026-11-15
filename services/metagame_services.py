from datetime import date
from custom_errors import KnownError
from data.metagame_data import (
    FormatLockedMetagame,
    GetWholeMetagame,
    RegionLockedMetagame,
    StoreMetagame,
)
from tuple_conversions import (
    Format,
    Game,
    Hub,
    InteractionObjects,
    MetagameResult,
    Region,
    Store,
)


async def GetMetagameForContext(
    objects: InteractionObjects,
    is_data_guild: bool,
    start_date: date,
    end_date: date,
) -> tuple[list[MetagameResult], str]:
    if not objects.game or not objects.format:
        raise KnownError(
            "This channel is not set up with a game or format to view a metagame."
        )

    format_name = objects.format.format_name.title()
    if is_data_guild:
        data = await GetWholeMetagame(
            objects.game.id, objects.format.id, start_date, end_date
        )
        return data, format_name

    if objects.store:
        data = await StoreMetagame(
            objects.store,
            objects.game,
            objects.format,
            start_date,
            end_date,
        )
        return data, format_name

    if objects.hub and objects.hub.region_id:
        data = await RegionLockedMetagame(
            objects.hub,
            objects.game,
            objects.format,
            start_date,
            end_date,
        )
        return data, format_name

    if objects.hub:
        data = await FormatLockedMetagame(
            objects.hub,
            objects.region,
            start_date,
            end_date,
        )
        title_name = (
            objects.region.region_name.title()
            if objects.region
            else f"General {format_name}"
        )
        return data, title_name

    raise KnownError(
        "This channel is not set up with a store or hub to view a metagame."
    )
