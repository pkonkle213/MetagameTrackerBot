from typing import NamedTuple

from psycopg.rows import class_row

from infrastructure.database import database_connection
from psycopg.rows import scalar_row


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


async def GetArchetypeFeed(discord_id: int, game_id: int) -> int | None:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=scalar_row) as cur,
    ):
        command = """
        SELECT channel_id
        FROM archetype_feeds
        WHERE discord_id = %s
          AND game_id = %s
        """
        await cur.execute(command, [discord_id, game_id])
        return await cur.fetchone()
