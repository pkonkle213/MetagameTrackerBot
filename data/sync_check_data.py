from psycopg.rows import scalar_row

from infrastructure.database import database_connection
from settings import FIVE6STOREID


async def GetFive6Users() -> list[int]:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=scalar_row) as cur,
    ):
        command = """
        SELECT DISTINCT submitter_id
        FROM player_names
        WHERE discord_id = %s
        """
        await cur.execute(command, [FIVE6STOREID])
        return await cur.fetchall()


async def GetPaidUsers() -> list[int]:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=scalar_row) as cur,
    ):
        command = """
        SELECT DISTINCT user_id
        FROM payments_view
        WHERE subscription_level = 'player'
          AND range_end >= NOW()
        """
        await cur.execute(command)
        return await cur.fetchall()


async def GetStores(paid: bool = False) -> list[int]:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=scalar_row) as cur,
    ):
        command = """
        SELECT discord_id
        FROM stores_view
        WHERE (%s = FALSE OR is_paid = TRUE)
        """
        await cur.execute(command, [paid])
        return await cur.fetchall()


async def GetHubs(paid: bool = False) -> list[int]:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=scalar_row) as cur,
    ):
        command = """
        SELECT discord_id
        FROM hubs_view
        WHERE (%s = FALSE OR is_paid = TRUE)
        """
        await cur.execute(command, [paid])
        return await cur.fetchall()
