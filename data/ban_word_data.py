from typing import Any, NamedTuple

from psycopg.rows import class_row, scalar_row, TupleRow

from infrastructure.database import database_connection
from tuple_conversions import Format, Game, Store


class Word(NamedTuple):
    id: int
    banned_word: str


async def AddWord(word: str) -> Word | None:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=class_row(Word)) as cur,
    ):
        criteria = [word]
        command = """
        INSERT INTO BadWords (badword)
        VALUES (%s)
        RETURNING id, banned_word
        """

        await cur.execute(command, criteria)
        await conn.commit()
        return await cur.fetchone()


async def GetWord(word: str) -> Word | None:
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=class_row(Word)) as cur,
    ):
        command = """
        SELECT
            id,
            INITCAP(banned_word) as banned_word
        FROM
            banned_words
        WHERE
            UPPER(banned_word) = UPPER(%s)
        """

        criteria = [word]
        await cur.execute(command, criteria)
        row = await cur.fetchone()
        return row


async def MatchDisabledArchetypes(discord_id: int, user_id: int) -> int:
    days = 30
    async with (
        database_connection() as conn,
        conn.cursor(row_factory=scalar_row) as cur,
    ):
        command = """
        SELECT
            COUNT(*)
        FROM
            archetype_submissions asu
            INNER JOIN events e ON e.id = asu.event_id
        WHERE
            e.discord_id = %s
            AND asu.submitter_id = %s
            AND asu.reported = TRUE
            AND e.event_date BETWEEN current_date - %s AND current_date
        """

        criteria = [discord_id, user_id, days]
        await cur.execute(command, criteria)
        count = await cur.fetchone()
        return count if count else 0


async def DisableMatchingWords(discord_id: int, word: str) -> None:
    async with (
        database_connection() as conn,
        conn.cursor() as cur,
    ):
        word_inject = "%" + word + "%"
        command = """
        UPDATE archetype_submissions
        SET reported = True
        WHERE event_id IN (
            SELECT id
            FROM events
            WHERE discord_id = %s
        )
        AND archetype_played LIKE %s
        """

        criteria = [discord_id, word_inject]
        await cur.execute(command, criteria)
        await conn.commit()


async def AddBadWordBridge(discord_id: int, word_id: int) -> bool:
    async with (
        database_connection() as conn,
        conn.cursor() as cur,
    ):
        command = """
        INSERT INTO banned_words_stores (discord_id, banned_word_id)
        VALUES (%s, %s)
        RETURNING *
        """

        criteria = [discord_id, word_id]
        await cur.execute(command, criteria)
        await conn.commit()
        row = await cur.fetchone()
        return bool(row)


async def CheckStoreBannedWords(discord_id: int, archetype: str) -> bool:
    async with (
        database_connection() as conn,
        conn.cursor() as cur,
    ):
        command = """
        SELECT
            *
        FROM
            banned_words b
            INNER JOIN banned_words_stores bs ON b.id = bs.banned_word_id
        WHERE
            bs.discord_id = %s
            AND POSITION(banned_word IN %s) > 0
        """

        criteria = [discord_id, archetype]
        await cur.execute(command, criteria)
        rows = await cur.fetchall()
        return len(rows) > 0


async def GetOffenders(
    game: Game | None, format: Format | None, store: Store
) -> list[TupleRow]:
    columns = [
        "asu.date_submitted::date AS date_submitted",
        "asu.submitter_username",
        "asu.submitter_id",
        "e.event_date",
    ]
    if game is None:
        columns.append("g.game_name")
    if format is None:
        columns.append("f.format_name")
    columns.extend(["asu.player_name", "asu.archetype_played"])

    filters = ["asu.reported = TRUE", "e.discord_id = %s"]
    criteria: list[Any] = [store.discord_id]
    if game is not None:
        filters.append("e.game_id = %s")
        criteria.append(game.id)
    if format is not None:
        filters.append("e.format_id = %s")
        criteria.append(format.id)

    async with (
        database_connection() as conn,
        conn.cursor() as cur,
    ):
        command = f"""
        SELECT {", ".join(columns)}
        FROM archetype_submissions asu
            INNER JOIN Events e on e.id = asu.event_id
            INNER JOIN Games g on g.id = e.game_id
            INNER JOIN Formats f on f.id = e.format_id
        WHERE {" AND ".join(filters)}
        ORDER BY asu.date_submitted DESC
        """

        await cur.execute(command, criteria)
        rows = await cur.fetchall()
        return rows
