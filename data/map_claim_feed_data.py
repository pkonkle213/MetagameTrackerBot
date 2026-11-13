from typing import NamedTuple

from psycopg.rows import class_row

from infrastructure.database import database_connection


class MappedClaimFeed(NamedTuple):
    discord_id: int
    channel_id: int
    game_id: int


async def AddClaimFeedMap(
    discord_id: int, channel_id: int, game_id: int
) -> MappedClaimFeed | None:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=class_row(MappedClaimFeed)) as cur,
    ):
        command = """
        INSERT INTO archetype_feeds (discord_id, channel_id, game_id)
        VALUES (%s, %s, %s)
        RETURNING *
        """

        await cur.execute(command, [discord_id, channel_id, game_id])
        await conn.commit()
        return await cur.fetchone()
