from psycopg.rows import class_row, scalar_row

from infrastructure.database import database_connection
from tuple_conversions import Game


async def AddGameMap(discord_id: int, game_id: int, category_id: int) -> bool:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=scalar_row) as cur,
    ):
        command = """
        INSERT INTO game_category_maps
        (discord_id,
        game_id,
        category_id)
        VALUES
        (%s, %s, %s)
        ON CONFLICT (discord_id, category_id) DO UPDATE
        SET game_id = EXCLUDED.game_id
        RETURNING 1
        """

        await cur.execute(command, (discord_id, game_id, category_id))
        return await cur.fetchone() is not None


async def GetAllGames() -> list[Game]:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=class_row(Game)) as cur,
    ):
        command = """
        SELECT
            id,
            game_name
        FROM
            games
        ORDER BY
            game_name
        """
        await cur.execute(command)
        rows = await cur.fetchall()
        return rows
