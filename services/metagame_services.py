from datetime import date
from tuple_conversions import MetagameResult, Store, Format, Game, Hub, Region
from data.metagame_data import GetTheMetagame


async def GetWholeMetagame(
    game_id: int,
    format_id: int,
    start_date: date,
    end_date: date,
    minimum_metagame_percent: float = 0.02,
) -> list[MetagameResult]:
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
    WHERE
        e.event_date BETWEEN '{start_date}' AND '{end_date}'
        AND e.game_id = {game_id}
        AND e.format_id = {format_id}
        AND s.used_for_data = TRUE
    """

    return await GetTheMetagame(criteria, minimum_metagame_percent)


async def RegionLockedMetagame(
    hub: Hub,
    game: Game,
    format: Format,
    start_date: date,
    end_date: date,
) -> list[MetagameResult]:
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
        INNER JOIN format_channel_maps fcm ON fcm.format_id = e.format_id
        INNER JOIN hubs_view hv ON hv.region_id = s.region_id
    WHERE
        e.event_date BETWEEN '{start_date}' AND '{end_date}'
        AND hv.discord_id = {hub.discord_id}
        AND fcm.format_id = {format.id}
    """

    return await GetTheMetagame(criteria)


async def FormatLockedMetagame(
    hub: Hub,
    game: Game,
    format: Format,
    region: Region | None,
    start_date: date,
    end_date: date,
) -> list[MetagameResult]:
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
        e.event_date BETWEEN '{start_date}' AND '{end_date}'
        AND hv.discord_id = {hub.discord_id}
        {f"AND rcm.region_id = {region.id}" if region else ""}
    """

    return await GetTheMetagame(criteria)


async def StoreMetagame(
    store: Store,
    game: Game,
    format: Format,
    date_start: date,
    date_end: date,
) -> list[MetagameResult]:
    criteria = f"""  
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
        e.event_date BETWEEN '{date_start}' AND '{date_end}'
        AND s.discord_id = {store.discord_id}
        AND e.format_id = {format.id}
        AND e.game_id = {game.id}
    """

    return await GetTheMetagame(criteria)
