from psycopg.rows import class_row

from infrastructure.database import database_connection
from settings import DATAGUILDID
from tuple_conversions import Format, HubInvite, Store


async def GetConnectedHubsInvites(store: Store, format: Format) -> list[HubInvite]:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=class_row(HubInvite)) as cur,
    ):
        command = """
        (
            SELECT
            h.hub_name,
            h.invite
            FROM
            hubs_view h
            WHERE
            h.discord_id = %s
        )
        UNION ALL
        (
            SELECT
            h.hub_name,
            h.invite
            FROM
            hubs_view h
            INNER JOIN format_channel_maps fcm ON fcm.discord_id = h.discord_id
            WHERE
            h.region_id = %s
            AND fcm.format_id = %s
        )
        UNION ALL
        (
            SELECT
            h.hub_name,
            h.invite
            FROM
            hubs_view h
            INNER JOIN region_channel_maps rcm ON rcm.discord_id = h.discord_id
            WHERE
            rcm.region_id = %s
            AND h.format_lock = %s
        )
        """

        await cur.execute(
            command,
            [DATAGUILDID, store.region_id, format.id, store.region_id, format.id],
        )
        rows = await cur.fetchall()
        return rows
