from datetime import date, timedelta

from psycopg import AsyncConnection
from psycopg.rows import class_row, scalar_row

from custom_errors import KnownError
from settings import DATABASE_URL
from tuple_conversions import Format, Game, LastArchetype, Store, TopDeck, Hub


async def GetAttendanceRate(
    user_id: int, discord_id: int, game: Game | None, format: Format | None
) -> float:
    async with (
        await AsyncConnection.connect(DATABASE_URL) as conn,
        conn.cursor(row_factory=scalar_row) as cur,
    ):
        command = f"""
        WITH
          discord AS (
            SELECT
              1181043866833518662 AS discord_id
          ),
          selected_events AS (
            SELECT
              id
            FROM
              events e
              INNER JOIN discord d ON d.discord_id = e.discord_id
            UNION
            SELECT
              e.id
            FROM
              stores_approved_hubs sah
              INNER JOIN discord d ON d.discord_id = sah.hub_discord_id
              INNER JOIN events e ON e.discord_id = sah.store_discord_id
          ),
          all_events AS (
            SELECT
              e.id
            FROM
              selected_events ae
              INNER JOIN events e ON e.id = ae.id
            WHERE
              event_date >= CURRENT_DATE - INTERVAL '1 year'
              {f"AND e.game_id = %s" if game else ""}
              {f"AND e.format_id = %s" if format else ""}
          ),
          attended_events AS (
            SELECT
              event_id,
              fs.player_name
            FROM
              full_standings fs
              INNER JOIN events_view e ON e.id = fs.event_id
              INNER JOIN player_names pn ON pn.discord_id = e.discord_id
              AND upper(pn.player_name) = upper(fs.player_name)
            WHERE
              pn.submitter_id = %s
          )
        SELECT
          ROUND(
            100.0 * SUM(
              CASE
                WHEN player_name IS NOT NULL THEN 1
                ELSE 0
              END
            ) / COUNT(*),
            2
          ) AS attendance_percent
        FROM
          all_events al
          LEFT JOIN attended_events att ON att.event_id = al.id
        """

        criteria = [discord_id]

        if game:
            criteria.append(game.id)
        if format:
            criteria.append(format.id)

        criteria.append(user_id)

        await cur.execute(command, criteria)
        attendance = await cur.fetchone()
        if not attendance:
            raise KnownError("Player hasn't attended any events")
        return attendance


async def GetWinPercentage(
    user_id: int, discord_id: int, game: Game | None, format: Format | None
) -> float:
    async with (
        await AsyncConnection.connect(DATABASE_URL) as conn,
        conn.cursor(row_factory=scalar_row) as cur,
    ):
        command = f"""
        WITH
          discord AS (
            SELECT
              {discord_id} AS discord_id
          ),
          selected_events AS (
            SELECT
              id
            FROM
              events e
              INNER JOIN discord d ON d.discord_id = e.discord_id
            UNION
            SELECT
              e.id
            FROM
              stores_approved_hubs sah
              INNER JOIN discord d ON d.discord_id = sah.hub_discord_id
              INNER JOIN events e ON e.discord_id = sah.store_discord_id
          ),
          filtered_events AS (
            SELECT
              e.id,
              e.discord_id
            FROM
              selected_events ae
              INNER JOIN events e ON e.id = ae.id
            WHERE
              e.event_date >= CURRENT_DATE - INTERVAL '1 year'
              {f"AND e.game_id = {game.id}" if game else ""}
              {f"AND e.format_id = {format.id}" if format else ""}
          )
        SELECT
          ROUND(
            100.0 * SUM(wins) / (SUM(wins) + SUM(losses) + SUM(draws)),
            2
          ) AS win_percentage
        FROM
          full_standings fs
          INNER JOIN filtered_events e ON fs.event_id = e.id
          INNER JOIN player_names pn ON UPPER(pn.player_name) = UPPER(fs.player_name)
          AND pn.discord_id = e.discord_id
        WHERE
          pn.submitter_id = {user_id}
        """

        await cur.execute(command)

        row = await cur.fetchone()
        if not row:
            raise KnownError("This person has not played any games")
        return row


async def GetLastArchetype(
    user_id: int, discord_id:int, game: Game, format: Format
) -> LastArchetype:
    async with (
        await AsyncConnection.connect(DATABASE_URL) as conn,
        conn.cursor(row_factory=class_row(LastArchetype)) as cur,
    ):
        command = f"""
        WITH
          discord AS (
            SELECT
              {discord_id} AS discord_id
          ),
          selected_events AS (
            SELECT
              id
            FROM
              events e
              INNER JOIN discord d ON d.discord_id = e.discord_id
            UNION
            SELECT
              e.id
            FROM
              stores_approved_hubs sah
              INNER JOIN discord d ON d.discord_id = sah.hub_discord_id
              INNER JOIN events e ON e.discord_id = sah.store_discord_id
          ),
          filtered_events AS (
            SELECT
              e.id,
              e.discord_id,
              e.event_date,
              g.game_name,
              f.format_name
            FROM
              selected_events ae
              INNER JOIN events e ON e.id = ae.id
              INNER JOIN games g ON g.id = e.game_id
              INNER JOIN formats f ON f.id = e.format_id
            WHERE
              e.event_date >= CURRENT_DATE - INTERVAL '1 year'
              {f"AND e.game_id = {game.id}" if game else ""}
              {f"AND e.format_id = {format.id}" if format else ""}
            ORDER BY
              e.event_date DESC
          ),
          basic_chart AS (
            SELECT
              TO_CHAR(e.event_date, 'MM/DD') AS event_date,
              game_name,
              format_name,
              ua.archetype_played
            FROM
              filtered_events e
              INNER JOIN full_standings fs ON fs.event_id = e.id
              INNER JOIN player_names pn ON UPPER(pn.player_name) = UPPER(fs.player_name)
              AND pn.discord_id = e.discord_id
              INNER JOIN unique_archetypes ua ON e.id = ua.event_id
              AND UPPER(ua.player_name) = UPPER(fs.player_name)
            WHERE
              pn.submitter_id = {user_id}
            ORDER BY
              e.event_date DESC
          )
        SELECT
          DISTINCT ON (game_name, format_name)
          event_date {"|| game_name" if not game else ""}{" || format_name" if not format else ""},
          archetype_played
        FROM
          basic_chart
        """

        await cur.execute(command)
        row = await cur.fetchall()
        return row


async def GetMostPlayed(
    user_id: int, store: Store, game: Game, format: Format
) -> list[TopDeck]:
    async with (
        await AsyncConnection.connect(DATABASE_URL) as conn,
        conn.cursor(row_factory=class_row(TopDeck)) as cur,
    ):
        command = """
        WITH
            results AS (
            SELECT
                archetype_played,
                wins,
                losses,
                draws
            FROM
                full_standings fs
                INNER JOIN events e ON fs.event_id = e.id
                INNER JOIN player_names pn ON UPPER(pn.player_name) = UPPER(fs.player_name)
                AND pn.discord_id = e.discord_id
                INNER JOIN unique_archetypes ua ON e.id = ua.event_id
                AND UPPER(ua.player_name) = UPPER(fs.player_name)
            WHERE
                e.discord_id = %s
                AND pn.submitter_id = %s
                AND e.format_id = %s
                AND e.game_id = %s
                AND e.event_date >= CURRENT_DATE - INTERVAL '1 year'
            )
            SELECT 
                archetype_played,
                ROUND(
                    100.0 * SUM(wins) / (SUM(wins) + SUM(losses) + SUM(draws)),
                    2
                ) AS win_percentage,
                ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS chance_played
            FROM
                results
            GROUP BY
                archetype_played
            ORDER BY
                3 DESC,
                1
            LIMIT
                3
        """

        await cur.execute(command, [store.discord_id, user_id, format.id, game.id])
        rows = await cur.fetchall()
        return rows
