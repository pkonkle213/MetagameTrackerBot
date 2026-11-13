from typing import NamedTuple

from psycopg.rows import class_row

from infrastructure.database import database_connection
from tuple_conversions import Hub, Region


async def GetRegions() -> list[Region]:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=class_row(Region)) as cur,
    ):
        command = """
        SELECT
            id,
            region_name
        FROM
            regions
        ORDER BY
            region_name
        """

        await cur.execute(command)
        rows = await cur.fetchall()
        return rows


async def GetHub(discord_id: int) -> Hub | None:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=class_row(Hub)) as cur,
    ):
        command = """
        SELECT
            *
        FROM
            hubs_view
        WHERE
            discord_id = %s
        """

        await cur.execute(command, [discord_id])
        return await cur.fetchone()


class RegionMap(NamedTuple):
    discord_id: int
    channel_id: int
    region_id: int


async def AddRegionMap(
    hub: Hub, channel_id: int, region: Region
) -> RegionMap | None:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=class_row(RegionMap)) as cur,
    ):
        command = """
        INSERT INTO region_channel_maps (discord_id, channel_id, region_id)
        VALUES (%s, %s, %s)
        ON CONFLICT (discord_id, channel_id) DO UPDATE
        SET region_id = EXCLUDED.region_id
        RETURNING *
        """

        await cur.execute(command, [hub.discord_id, channel_id, region.id])
        return await cur.fetchone()
