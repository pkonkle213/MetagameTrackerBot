from datetime import date
from typing import NamedTuple

from psycopg.rows import class_row, scalar_row

from infrastructure.database import database_connection
from tuple_conversions import Event, Format, Game, Hub, PlayerArchetype, Region, Store


async def CompleteEvent(event_id: int) -> bool:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=scalar_row) as cur,
    ):
        command = """
        UPDATE
            events
        SET
            is_complete = TRUE
        WHERE
            id = %s
        RETURNING
            id
        """

        await cur.execute(command, [event_id])
        await conn.commit()
        row = await cur.fetchone()
        return bool(row)


async def UpdateEventDetails(
    event_id: int, event_name: str, event_date: date, custom_event_id: int
) -> bool:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=scalar_row) as cur,
    ):
        command = """
        UPDATE events
        SET
            event_name = %s,
            event_date = %s,
            custom_event_id = %s
        WHERE id = %s
        RETURNING id
        """
        await cur.execute(command, [event_name, event_date, custom_event_id, event_id])
        row = await cur.fetchone()
        await conn.commit()
        return row is not None


async def GetEvent(event_id: int) -> Event | None:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=class_row(Event)) as cur,
    ):
        command = """
        SELECT
            id,
            custom_event_id,
            discord_id,
            event_date,
            game_id,
            format_id,
            last_update,
            event_type_id,
            event_name,
            reported_as,
            league_id,
            created_by,
            created_at,
            is_complete
        FROM
            events_view
        WHERE
            id = %s
        """

        await cur.execute(command, [event_id])
        return await cur.fetchone()


async def CreateEvent(event: Event, user_id: int) -> int | None:
    event_type_id = int(event.event_type_id)
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=scalar_row) as cur,
    ):
        command = """
        INSERT INTO Events
        (event_date
        , discord_id
        , game_id
        , format_id
        , last_update
        , event_name
        , event_type_id
        , created_at
        , created_by
        , league_id
        , custom_event_id
        )
        VALUES
        (%s
        , %s
        , %s
        , %s
        , 0
        , %s
        , %s
        , CURRENT_TIMESTAMP AT TIME ZONE 'America/New_York'
        , %s
        , %s
        , %s
        )
        RETURNING id
        """

        await cur.execute(
            command,
            [
                event.event_date,
                event.discord_id,
                event.game_id,
                event.format_id,
                event.event_name,
                event_type_id if event_type_id > 0 else 3,
                user_id,
                -event_type_id if event_type_id < 0 else None,
                event.custom_event_id or None,
            ],
        )
        return await cur.fetchone()


async def GetPlayersInEvent(event_id: int) -> list[PlayerArchetype]:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=class_row(PlayerArchetype)) as cur,
    ):
        command = """
        SELECT
            INITCAP(fs.player_name) as player_name,
            ua.archetype_played
        FROM
            full_standings fs
            LEFT JOIN unique_archetypes ua ON ua.event_id = fs.event_id
            AND upper(ua.player_name) = upper(fs.player_name)
        WHERE
            fs.event_id = %s
        ORDER BY
            INITCAP(fs.player_name)
        """

        await cur.execute(command, [event_id])
        rows = await cur.fetchall()

        return rows


class EventResult(NamedTuple):
    archetype_played: str
    wins: int
    losses: int
    draws: int


async def GetEventDetails(event_id: int) -> list[EventResult]:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=class_row(EventResult)) as cur,
    ):
        command = """
        SELECT
            COALESCE(archetype_played, 'Unknown') AS archetype_played,
            wins,
            losses,
            draws
        FROM
            full_standings fp
            LEFT JOIN unique_archetypes ua ON ua.event_id = fp.event_id
            AND UPPER(ua.player_name) = UPPER(fp.player_name)
        WHERE
            fp.event_id = %s
        ORDER BY
            2 DESC,
            4 DESC,
            3 DESC,
            1
        """

        await cur.execute(command, [event_id])  # type: ignore[arg-type]
        rows = await cur.fetchall()
        return rows


async def DeleteStandingsFromEvent(event_id: int) -> None:
    async with (
        database_connection() as conn,
        conn.cursor() as cur,
    ):
        command = """
        DELETE FROM standings
        WHERE event_id = %s
        """

        await cur.execute(command, [event_id])
        await conn.commit()


async def GetEvents(
    store: Store | None,
    hub: Hub | None,
    game: Game,
    format: Format,
    region: Region | None,
    is_submitter: bool,
) -> list[Event]:
    time_range = 4 if is_submitter else 2
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=class_row(Event)) as cur,
    ):
        command = """
        WITH
          criteria AS (
            SELECT
              %s::BIGINT AS store_discord_id,
              %s::BIGINT AS hub_discord_id,
              %s::INT AS game_id,
              %s::INT AS format_id,
              %s::INT AS region_id
          )
        (
          --Store Events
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
            INNER JOIN criteria c ON c.store_discord_id = e.discord_id
            AND c.game_id = e.game_id
            AND c.format_id = e.format_id
          WHERE
            e.event_date >= CURRENT_DATE - make_interval(weeks => %s)
        )
        UNION ALL
        (
          --Region Locked Hubs
          SELECT
            e.id,
            e.custom_event_id,
            e.discord_id,
            e.event_date,
            e.game_id,
            e.format_id,
            e.last_update,
            s.store_name || ' - ' || e.event_name AS event_name,
            e.event_type_id,
            e.reported_as,
            e.created_by,
            e.created_at,
            e.league_id,
            e.is_complete
          FROM
            events_view e
            INNER JOIN stores_view s ON s.discord_id = e.discord_id
            INNER JOIN hubs_view h ON h.region_id = s.region_id
            INNER JOIN criteria c ON c.hub_discord_id = h.discord_id
            AND c.region_id = h.region_id
            AND c.game_id = e.game_id
            AND c.format_id = e.format_id
          WHERE
            e.event_date >= CURRENT_DATE - make_interval(weeks => %s)
        )
        UNION ALL
        (
          --Format Locked Hubs
          SELECT
            e.id,
            e.custom_event_id,
            e.discord_id,
            e.event_date,
            e.game_id,
            e.format_id,
            e.last_update,
            s.store_name || ' - ' || e.event_name AS event_name,
            e.event_type_id,
            e.reported_as,
            e.created_by,
            e.created_at,
            e.league_id,
            e.is_complete
          FROM
            events_view e
            INNER JOIN stores s ON s.discord_id = e.discord_id
            INNER JOIN stores_approved_hubs sah ON sah.store_discord_id = e.discord_id
            AND sah.game_id = e.game_id
            AND sah.format_id = e.format_id
            INNER JOIN hubs_view h ON h.discord_id = sah.hub_discord_id
            INNER JOIN region_channel_maps rcm ON rcm.discord_id = h.discord_id
            AND rcm.region_id = s.region_id
            INNER JOIN criteria c ON c.hub_discord_id = h.discord_id
            AND c.game_id = h.game_lock
            AND c.format_id = h.format_lock
            AND c.region_id = rcm.region_id
          WHERE
            e.event_date >= CURRENT_DATE - make_interval(weeks => %s)
        )
        ORDER BY
          event_date DESC
        LIMIT
          25
        """

        await cur.execute(
            command,
            [
                store.discord_id if store else None,
                hub.discord_id if hub else None,
                game.id,
                format.id,
                region.id if region else None,
                time_range,
                time_range,
            ],
        )
        rows = await cur.fetchall()
        return rows
