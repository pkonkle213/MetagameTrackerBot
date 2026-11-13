from psycopg.rows import scalar_row

from infrastructure.database import database_connection


async def GetEventReportedPercentage(event_id: int) -> float | None:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=scalar_row) as cur,
    ):
        command = """
        SELECT
            COUNT(
                CASE
                WHEN archetype_played IS NOT NULL THEN 1
                END
            ) / SUM(count(*)) OVER () AS percentage
        FROM
            full_standings fp
            LEFT OUTER JOIN unique_archetypes ua ON ua.event_id = fp.event_id
            AND UPPER(ua.player_name) = UPPER(fp.player_name)
        WHERE
            fp.event_id = %s
        """

        await cur.execute(command, [event_id])
        return await cur.fetchone()


async def UpdateEvent(event_id: int, update_target: int) -> int | None:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=scalar_row) as cur,
    ):
        command = """
        UPDATE events
        SET last_update = %s
        WHERE id = %s
        RETURNING id
        """

        await cur.execute(command, [update_target, event_id])
        await conn.commit()
        return await cur.fetchone()
