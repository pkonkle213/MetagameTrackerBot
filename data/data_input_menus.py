from psycopg.rows import class_row

from infrastructure.database import database_connection
from tuple_conversions import Event, EventType, Format, Game, Store


async def GetPreviousEvents(
    store: Store,
    game: Game,
    format: Format,
    event_type: int = 0,
    interval: int = 2,
    archetypes: bool = False,
) -> list[Event]:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=class_row(Event)) as cur,
    ):
        sort_by_event_date = archetypes or event_type != 0
        command = """
        SELECT
            e.id,
            e.custom_event_id,
            e.discord_id,
            e.event_date,
            e.game_id,
            e.format_id,
            e.last_update,
            e.event_name,
            e.event_type_id,
            e.reported_as,
            e.created_by,
            e.created_at,
            e.league_id,
            e.is_complete
        FROM
            events_view e
            INNER JOIN stores s ON s.discord_id = e.discord_id
            INNER JOIN games g ON g.id = e.game_id
            INNER JOIN formats f ON f.id = e.format_id
        WHERE
            s.discord_id = %s
            AND e.game_id = %s
            AND e.format_id = %s
            AND e.event_date >= CURRENT_DATE - make_interval(weeks => %s)
            AND (%s = 0 OR e.event_type_id = %s)
        ORDER BY
            CASE WHEN %s THEN e.event_date END DESC,
            CASE WHEN NOT %s THEN e.created_at END DESC
        LIMIT 24
        """

        await cur.execute(
            command,
            [
                store.discord_id,
                game.id,
                format.id,
                interval,
                event_type,
                event_type,
                sort_by_event_date,
                sort_by_event_date,
            ],
        )
        rows = await cur.fetchall()

        return rows


async def GetEventTypes(discord_id: int, game: Game, format: Format) -> list[EventType]:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=class_row(EventType)) as cur,
    ):
        command = """
        (
            SELECT
                - l.id AS id,
                name,
                COALESCE(COUNT(e.id),0) AS num_events
            FROM
                leagues l
                LEFT JOIN events e ON e.league_id = l.id
            WHERE
                end_date >= NOW()
                AND start_date <= NOW()
                AND l.discord_id = %s
                AND l.game_id = %s
                AND l.format_id = %s
            GROUP BY
                l.id
            ORDER BY
                end_date DESC,
                start_date DESC
            LIMIT 23
        )
        UNION ALL
        (
            SELECT
                id,
                event_type,
                0 AS num_events
            FROM
                event_types
            WHERE
                id NOT IN (3)
            ORDER BY
                id
        )
        LIMIT 25
        """

        await cur.execute(command, [discord_id, game.id, format.id])
        rows = await cur.fetchall()
        return rows
