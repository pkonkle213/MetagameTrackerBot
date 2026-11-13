from typing import NamedTuple

from infrastructure.database import database_connection
from psycopg.rows import class_row
from tuple_conversions import Format, Game


class PlayerDetails(NamedTuple):
    player_name: str
    archetypes: list[str]


async def GetArchetypeModalDetails(
    user_id: int, game: Game, format: Format
) -> PlayerDetails:
    """Get's a player's name and their 10 top played archetypes"""
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=class_row(PlayerDetails)) as cur,
    ):
        command = """
        WITH
            criteria AS (
                SELECT
                    %s AS user_id,
                    %s AS game_id,
                    %s AS format_id
            ),
            name AS (
                SELECT
                    player_name
                FROM
                    player_names pn
                    INNER JOIN criteria c ON c.user_id = pn.submitter_id
                GROUP BY
                    player_name
                ORDER BY
                    COUNT(*) DESC
                LIMIT
                    1
            ),
            archetypes AS (
                SELECT
                    INITCAP(pn.player_name) AS player_name,
                    ua.archetype_played
                FROM
                    unique_archetypes ua
                    INNER JOIN events e ON e.id = ua.event_id
                    INNER JOIN player_names pn ON e.discord_id = pn.discord_id
                    AND upper(ua.player_name) = upper(pn.player_name)
                    INNER JOIN criteria c ON c.user_id = pn.submitter_id
                    AND c.game_id = e.game_id
                    AND c.format_id = e.format_id
                GROUP BY
                    INITCAP(pn.player_name),
                    ua.archetype_played
                ORDER BY
                    COUNT(*) DESC
                LIMIT
                    10
            )
        SELECT
            n.player_name,
            COALESCE(
                ARRAY_AGG(a.archetype_played) FILTER (
                    WHERE a.archetype_played IS NOT NULL
                ),
                ARRAY[]::TEXT[]
            ) AS archetypes
        FROM
            name n
            LEFT JOIN archetypes a ON a.player_name = n.player_name
        GROUP BY
            n.player_name
        """

        criteria = [user_id, game.id, format.id]
        await cur.execute(command, criteria)
        row = await cur.fetchone()
        if not row:
            return PlayerDetails("", [])
        return row


async def GetUserName(userId: int) -> str:
    """Gets the user's name from the database"""
    async with (
        database_connection() as conn,
        conn.cursor() as cur,
    ):
        command = """
        SELECT
            player_name
        FROM
            player_names
        WHERE
            submitter_id = %s
        GROUP BY
            player_name
        ORDER BY
            COUNT(*) DESC
        LIMIT 1
        """

        criteria = [userId]
        await cur.execute(command, criteria)
        row = await cur.fetchone()
        return row[0] if row else ""
