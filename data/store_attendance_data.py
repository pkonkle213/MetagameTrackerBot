from datetime import date
from typing import Any

from infrastructure.database import database_connection
from tuple_conversions import Format, Game, Store, Region, Hub


async def GetHubAttendance(
    hub: Hub,
    region: Region | None,
    game: Game,
    format: Format | None,
    start_date: date,
    end_date: date,
) -> list[Any]:
    async with (
        database_connection() as conn,
        conn.cursor() as cur,
    ):
        format_column = "" if format else "INITCAP(f.format_name) AS format_name,"
        filters = ["e.event_date BETWEEN %s AND %s", "e.game_id = %s"]
        parameters: list[Any] = [start_date, end_date, game.id]
        if format:
            filters.append("e.format_id = %s")
            parameters.append(format.id)
        if region:
            filters.append("s.region_id = %s")
            parameters.append(region.id)
        else:
            filters.append("rcm.discord_id = %s")
            parameters.append(hub.discord_id)

        command = f"""
        SELECT
            TO_CHAR(e.event_date, 'MM/DD') as event_date,
            INITCAP(s.store_name) AS store_name,
            {format_column}
            INITCAP(e.event_name) as event_name,
            COUNT(*)
        FROM
            full_standings fp
            INNER JOIN events e ON e.id = fp.event_id
            INNER JOIN stores s ON s.discord_id = e.discord_id
            INNER JOIN formats f ON f.id = e.format_id
            INNER JOIN region_channel_maps rcm ON rcm.region_id = s.region_id
        WHERE
            {" AND ".join(filters)}
        GROUP BY
            format_id,
            f.format_name,
            e.event_date,
            e.game_id,
            s.store_name,
            e.event_name
        ORDER BY
            e.event_date DESC
        """

        await cur.execute(command, parameters)
        rows = await cur.fetchall()
        return rows


async def GetStoreAttendance(
    store: Store, game: Game, format: Format | None, start_date: date, end_date: date
) -> list[Any]:
    async with (
        database_connection() as conn,
        conn.cursor() as cur,
    ):
        format_column = "f.format_name," if not format else ""
        format_grouping = "e.format_id, f.format_name," if not format else ""
        filters = ["e.event_date BETWEEN %s AND %s", "e.game_id = %s"]
        parameters: list[Any] = [start_date, end_date, game.id]
        if format:
            filters.append("e.format_id = %s")
            parameters.append(format.id)
        filters.append("s.discord_id = %s")
        parameters.append(store.discord_id)

        command = f"""
        SELECT
            TO_CHAR(e.event_date, 'MM/DD') as event_date,
            {format_column}
            e.event_name,
            COUNT(*)
        FROM
            full_standings fp
            INNER JOIN events e ON e.id = fp.event_id
            INNER JOIN stores s ON s.discord_id = e.discord_id
            INNER JOIN formats f ON f.id = e.format_id
        WHERE
            {" AND ".join(filters)}
        GROUP BY
            {format_grouping}
            e.event_date,
            e.game_id,
            e.event_name
        ORDER BY
            e.event_date DESC
        """

        await cur.execute(command, parameters)
        rows = await cur.fetchall()
        return rows


async def GetStoreAttendanceGraph(
    store: Store,
    game: Game | None,
    format: Format | None,
    start_date: date,
    end_date: date,
) -> list[Any]:
    async with (
        database_connection() as conn,
        conn.cursor() as cur,
    ):
        filters = ["e.event_date BETWEEN %s AND %s", "s.discord_id = %s"]
        params: list[Any] = [start_date, end_date, store.discord_id]
        if game:
            filters.append("e.game_id = %s")
            params.append(game.id)
        if format:
            filters.append("e.format_id = %s")
            params.append(format.id)
        command = f"""
        SELECT
            e.event_date,
            e.event_name,
            g.game_name,
            f.format_name,
            COUNT(fp.player_name)
        FROM
            events e
            INNER JOIN stores s ON s.discord_id = e.discord_id
            INNER JOIN games g ON g.id = e.game_id
            INNER JOIN formats f ON f.id = e.format_id
            INNER JOIN full_standings fp ON fp.event_id = e.id
        WHERE
            {" AND ".join(filters)}
        GROUP BY
            e.id,
            e.event_date,
            e.event_name,
            g.game_name,
            f.format_name
        ORDER BY
            e.event_date,
            e.id
        """
        await cur.execute(command, params)
        return await cur.fetchall()
