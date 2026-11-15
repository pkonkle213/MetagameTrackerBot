from psycopg.rows import class_row

from infrastructure.database import database_connection
from tuple_conversions import ChannelFormatMapping, Event, Format, Game


async def AddFormatMap(discord_id: int, format_id: int, channel_id: int) -> bool:
    async with (
        database_connection() as conn,
        conn.cursor() as cur,
    ):
        command = """
        INSERT INTO format_channel_maps
            (discord_id,
            format_id,
            channel_id)
        VALUES
            (%s, %s, %s)
        ON CONFLICT (discord_id, channel_id) DO UPDATE
        SET format_id = EXCLUDED.format_id
        RETURNING *
        """

        await cur.execute(command, [discord_id, format_id, channel_id])
        await conn.commit()
        row = await cur.fetchone()
        return bool(row)


async def GetFormatsByGameId(game: Game) -> list[Format]:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=class_row(Format)) as cur,
    ):
        command = """
        SELECT
            id,
            format_name,
            last_ban_update,
            is_limited,
            moxfield_check
        FROM
            formats
        WHERE
            game_id = %s
        ORDER BY
            format_name
        """
        await cur.execute(command, [game.id])
        rows = await cur.fetchall()
        return rows


async def GetFormatMapByEvent(event: Event) -> ChannelFormatMapping | None:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=class_row(ChannelFormatMapping)) as cur,
    ):
        command = """
        SELECT
            discord_id,
            channel_id,
            format_id
        FROM
            format_channel_maps
        WHERE
            discord_id = %s
            AND format_id = %s
        """
        await cur.execute(command, [event.discord_id, event.format_id])
        return await cur.fetchone()
