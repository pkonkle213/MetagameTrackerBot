from infrastructure.database import database_connection
from tuple_conversions import Store, Game, Format


async def UpdatePlayerNamesInStandings(
    store: Store, game: Game, format: Format, old_name: str, new_name: str
) -> int:
    async with (
        database_connection() as conn,
        conn.cursor() as cur,
    ):
        command = """
        UPDATE standings
        SET player_name = %s
        WHERE event_id IN (
            SELECT
                id
            FROM
                events
            WHERE
                discord_id = %s
                AND game_id = %s
                AND format_id = %s
        )
            AND UPPER(player_name) = UPPER(%s)
        RETURNING *
        """
        await cur.execute(
            command,
            (new_name, store.discord_id, game.id, format.id, old_name),
        )
        return cur.rowcount


async def UpdatePlayerNamesInPairings(
    store: Store, game: Game, format: Format, old_name: str, new_name: str
) -> int:
    async with (
        database_connection() as conn,
        conn.cursor() as cur,
    ):
        command = """
        UPDATE pairings
        SET player1_name = CASE WHEN UPPER(player1_name) = UPPER(%s) THEN %s ELSE player1_name END,
            player2_name = CASE WHEN UPPER(player2_name) = UPPER(%s) THEN %s ELSE player2_name END
        WHERE event_id IN (
            SELECT
                id
            FROM
                events
            WHERE
                discord_id = %s
                AND game_id = %s
                AND format_id = %s
        )
            AND (
                UPPER(player1_name) = UPPER(%s)
                OR UPPER(player2_name) = UPPER(%s)
            )
        RETURNING *
        """
        await cur.execute(
            command,
            (
                old_name,
                new_name,
                old_name,
                new_name,
                store.discord_id,
                game.id,
                format.id,
                old_name,
                old_name,
            ),
        )
        return cur.rowcount


async def UpdatePlayerNameInArchetypes(
    store: Store, game: Game, format: Format, old_name: str, new_name: str
) -> int:
    async with (
        database_connection() as conn,
        conn.cursor() as cur,
    ):
        command = """
        UPDATE archetype_submissions
        SET player_name = %s
        WHERE event_id IN (
            SELECT
                id
            FROM
                events
            WHERE
                discord_id = %s
                AND game_id = %s
                AND format_id = %s
        )
            AND UPPER(player_name) = UPPER(%s)
        RETURNING *
        """
        await cur.execute(
            command,
            (new_name, store.discord_id, game.id, format.id, old_name),
        )
        return cur.rowcount