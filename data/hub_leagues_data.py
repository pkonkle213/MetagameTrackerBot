import logging

from psycopg.rows import class_row

from infrastructure.database import database_connection
from tuple_conversions import Format, Game, Hub, Store

logger = logging.getLogger(__name__)


async def GetAllowedStores(hub: Hub, game: Game, format: Format) -> list[Store]:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=class_row(Store)) as cur,
    ):
        command = """
        SELECT
            sv.discord_id
            , sv.discord_name
            , sv.owner_id
            , sv.owner_name
            , sv.store_name
            , sv.store_address
            , sv.used_for_data
            , sv.region_id
            , sv.is_paid
        FROM
            stores_approved_hubs sah
            INNER JOIN stores_view sv ON sv.discord_id = sah.store_discord_id
        WHERE
            sah.hub_discord_id = %s
            AND sah.game_id = %s
            AND sah.format_id = %s
        LIMIT 25
        """

        await cur.execute(command, [hub.discord_id, game.id, format.id])
        return await cur.fetchall()


async def UpdateAssociatedStores(league_id: int, selected_store_ids: list[int]) -> bool:
    async with database_connection() as conn:
        delete_command = """
        DELETE FROM hub_league_stores
        WHERE league_id = %s
        """

        add_command = """
        INSERT INTO hub_league_stores (league_id, store_discord_id)
        SELECT
            %s,
            unnest(%s::bigint[])
        """

        try:
            async with conn.transaction():
                async with conn.cursor() as cur:
                    await cur.execute(delete_command, [league_id])
                    await cur.execute(add_command, [league_id, selected_store_ids])
            return True
        except Exception:
            logger.exception(
                "Unable to update associated stores for league %s", league_id
            )
            return False
