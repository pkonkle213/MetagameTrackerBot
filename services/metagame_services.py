from datetime import date
from custom_errors import KnownError
from data.metagame_data import GetTheMetagame
from tuple_conversions import (
    Format,
    Game,
    Hub,
    InteractionObjects,
    MetagameResult,
    Region,
    Store,
)


async def GetWholeMetagame(
    game_id: int,
    format_id: int,
    start_date: date,
    end_date: date
) -> list[MetagameResult]:
    criteria = """
    SELECT
        COALESCE(ua.archetype_played, 'Unknown') AS archetype_played,
        wins,
        losses,
        draws
    FROM
        full_standings fs
        LEFT JOIN unique_archetypes ua ON fs.event_id = ua.event_id
        AND UPPER(fs.player_name) = UPPER(ua.player_name)
        INNER JOIN events e ON fs.event_id = e.id
        INNER JOIN stores_view s ON e.discord_id = s.discord_id
    WHERE
        e.event_date BETWEEN %s AND %s
        AND e.game_id = %s
        AND e.format_id = %s
        AND s.used_for_data = TRUE
    """

    return await GetTheMetagame(
        criteria, [start_date, end_date, game_id, format_id]
    )


async def RegionLockedMetagame(
    hub: Hub,
    game: Game,
    format: Format,
    start_date: date,
    end_date: date,
) -> list[MetagameResult]:
    criteria = """
    SELECT
        COALESCE(ua.archetype_played, 'Unknown') AS archetype_played,
        wins,
        losses,
        draws
    FROM
        full_standings fs
        LEFT JOIN unique_archetypes ua ON fs.event_id = ua.event_id
        AND UPPER(fs.player_name) = UPPER(ua.player_name)
        INNER JOIN events e ON fs.event_id = e.id
        INNER JOIN stores_view s ON e.discord_id = s.discord_id
        INNER JOIN format_channel_maps fcm ON fcm.format_id = e.format_id
        INNER JOIN hubs_view hv ON hv.region_id = s.region_id
    WHERE
        e.event_date BETWEEN %s AND %s
        AND hv.discord_id = %s
        AND e.game_id = %s
        AND fcm.format_id = %s
    """

    return await GetTheMetagame(
        criteria, [start_date, end_date, hub.discord_id, game.id, format.id]
    )


async def FormatLockedMetagame(
    hub: Hub,
    region: Region | None,
    start_date: date,
    end_date: date,
) -> list[MetagameResult]:
    region_filter = "AND rcm.region_id = %s" if region else ""
    parameters: list[object] = [start_date, end_date, hub.discord_id]
    if region:
        parameters.append(region.id)

    criteria = f"""
    SELECT
        COALESCE(ua.archetype_played, 'Unknown') AS archetype_played,
        wins,
        losses,
        draws
    FROM
        full_standings fs
        LEFT JOIN unique_archetypes ua ON fs.event_id = ua.event_id
        AND UPPER(fs.player_name) = UPPER(ua.player_name)
        INNER JOIN events e ON fs.event_id = e.id
        INNER JOIN stores_view s ON e.discord_id = s.discord_id
        INNER JOIN region_channel_maps rcm ON rcm.region_id = s.region_id
        INNER JOIN hubs_view hv ON hv.format_lock = e.format_id
    WHERE
        e.event_date BETWEEN %s AND %s
        AND hv.discord_id = %s
        {region_filter}
    """

    return await GetTheMetagame(criteria, parameters)


async def StoreMetagame(
    store: Store,
    game: Game,
    format: Format,
    date_start: date,
    date_end: date,
) -> list[MetagameResult]:
    criteria = """
    SELECT
        COALESCE(ua.archetype_played, 'Unknown') AS archetype_played,
        wins,
        losses,
        draws
    FROM
        full_standings fp
        LEFT JOIN unique_archetypes ua ON fp.event_id = ua.event_id
        AND UPPER(fp.player_name) = UPPER(ua.player_name)
        INNER JOIN events e ON fp.event_id = e.id
        INNER JOIN stores s ON e.discord_id = s.discord_id
    WHERE
        e.event_date BETWEEN %s AND %s
        AND s.discord_id = %s
        AND e.format_id = %s
        AND e.game_id = %s
    """

    return await GetTheMetagame(
        criteria,
        [date_start, date_end, store.discord_id, format.id, game.id],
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
