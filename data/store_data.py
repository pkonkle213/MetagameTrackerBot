import logging

from discord import Interaction, Guild, Member
from infrastructure.database import database_connection
from psycopg.rows import class_row, scalar_row
from tuple_conversions import Store, Event, ChannelFormatMapping, Hub, Game, Format

logger = logging.getLogger(__name__)


async def GetStoresWithOwners() -> list[Store]:
    """Gets every store and its owner from the stores view."""
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=class_row(Store)) as cur,
    ):
        command = """
        SELECT
            discord_id,
            discord_name,
            store_name,
            owner_id,
            owner_name,
            store_address,
            used_for_data,
            region_id,
            is_paid
        FROM
            stores_view
        ORDER BY
            store_name
        """
        await cur.execute(command)
        return await cur.fetchall()


async def UpdateHub(
    interaction: Interaction, discord_id: int, hub_name: str, hub_invite: str
) -> int | None:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=scalar_row) as cur,
    ):
        hub_command = """
        UPDATE hubs
        SET hub_name = %s
            , invite = %s
        WHERE discord_id = %s
        RETURNING discord_id
        """
        await cur.execute(hub_command, [hub_name, hub_invite, discord_id])
        row = await cur.fetchone()
        if row is None:
            return None

        discord_command = """
        UPDATE discords
        SET discord_name = %s
            , owner_id = %s
            , owner_name = %s
        WHERE discord_id = %s
        """
        guild: Guild = interaction.guild
        owner: Member = guild.owner
        await cur.execute(
            discord_command, [guild.name, guild.owner_id, owner.name, discord_id]
        )
        return row


async def UpdateApprovedHubs(
    store: Store, game: Game | None, format: Format | None, hubs: list[int]
) -> bool:
    async with database_connection() as conn:
        try:
            async with conn.transaction():
                async with conn.cursor() as cur:
                    delete_command = """
                    DELETE FROM stores_approved_hubs
                    WHERE store_discord_id = %s
                        AND game_id IS NOT DISTINCT FROM %s
                        AND format_id IS NOT DISTINCT FROM %s
                        AND region_id IS NOT DISTINCT FROM %s
                    """
                    await cur.execute(
                        delete_command,
                        [
                            store.discord_id,
                            game.id if game else None,
                            format.id if format else None,
                            store.region_id or None,
                        ],
                    )

                    insert_command = """
                    INSERT INTO stores_approved_hubs
                        (store_discord_id, region_id, game_id, format_id, hub_discord_id)
                    SELECT %s, %s, %s, %s, unnest(%s::bigint[])
                    """
                    await cur.execute(
                        insert_command,
                        [
                            store.discord_id,
                            store.region_id or None,
                            game.id if game else None,
                            format.id if format else None,
                            hubs,
                        ],
                    )
        except Exception:
            logger.exception("Unable to replace approved hubs for store %s", store.discord_id)
            return False
        return True


async def UpdateStore(
    interaction: Interaction,
    store: Store,
    store_name: str,
    store_address: str,
    melee_id: str | None,
    melee_secret: str | None,
) -> int | None:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=scalar_row) as cur,
    ):
        store_command = """
        UPDATE stores
        SET store_name = %s
            , store_address = %s
            , melee_client_id = %s
            , melee_client_secret = %s
        WHERE discord_id = %s
        RETURNING discord_id
        """

        await cur.execute(
            store_command,
            [store_name, store_address, melee_id, melee_secret, store.discord_id],
        )
        row = await cur.fetchone()
        if row is None:
            return None

        discord_command = """
        UPDATE discords
        SET discord_name = %s
            , owner_id = %s
            , owner_name = %s
        WHERE discord_id = %s
        """
        guild: Guild = interaction.guild
        owner: Member = guild.owner
        await cur.execute(
            discord_command,
            [guild.name, guild.owner_id, owner.name, store.discord_id],
        )
        return row


async def DeleteStore(discord_id: int) -> bool:
    async with (
        database_connection() as conn,
        conn.cursor() as cur,
    ):
        command = """
        DELETE FROM Stores
        WHERE discord_id = %s
        RETURNING TRUE
        """
        await cur.execute(command, [discord_id])
        await conn.commit()
        success = await cur.fetchone()
        return bool(success)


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
            format_channel_maps fcm
        WHERE
            fcm.discord_id = %s
            AND fcm.format_id = %s
        """

        await cur.execute(command, [event.discord_id, event.format_id])
        return await cur.fetchone()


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


async def AddStore(discord_id: int) -> int | None:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=scalar_row) as cur,
    ):
        command = """
        INSERT INTO stores (discord_id, used_for_data)
        VALUES (%s, TRUE)
        RETURNING discord_id
        """

        await cur.execute(command, [discord_id])
        await conn.commit()
        return await cur.fetchone()


async def GetArchetypeFeed(discord_id: int, game_id: int) -> int | None:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=scalar_row) as cur,
    ):
        command = """
        SELECT
            channel_id
        FROM
            archetype_feeds
        WHERE
            discord_id = %s
            AND game_id = %s
        """

        await cur.execute(command, [discord_id, game_id])
        return await cur.fetchone()
