from psycopg.rows import scalar_row

from infrastructure.database import database_connection


async def UpdateDiscordProfile(
    cursor,
    discord_id: int,
    discord_name: str,
    owner_id: int,
    owner_name: str,
) -> None:
    command = """
    UPDATE discords
    SET discord_name = %s
        , owner_id = %s
        , owner_name = %s
    WHERE discord_id = %s
    """
    await cursor.execute(
        command, [discord_name, owner_id, owner_name, discord_id]
    )


async def AddDiscord(
    discord_id: int, discord_name: str, owner_id: int, owner_name: str
) -> int | None:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=scalar_row) as cur,
    ):
        command = """
        INSERT INTO discords (discord_id, discord_name, owner_id, owner_name)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (discord_id) DO UPDATE
        SET discord_name = %s, owner_id = %s, owner_name = %s
        RETURNING discord_id
        """
        criteria = [discord_id, discord_name, owner_id, owner_name]
        await cur.execute(command, criteria + criteria[1:])
        await conn.commit()
        return await cur.fetchone()
