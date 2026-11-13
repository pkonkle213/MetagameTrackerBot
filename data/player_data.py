from datetime import date
from psycopg.rows import class_row

from infrastructure.database import database_connection
from tuple_conversions import Format, Game, Store, TopPlayers


async def GetStats(
    discord_id: int,
    game: Game,
    format: Format | None,
    user_id: int,
    start_date: date,
    end_date: date,
):
    format_filter = "AND e.format_id = %s" if format else ""
    parameters: list[object] = [user_id]
    if format:
        parameters.append(format.id)
    parameters.extend([game.id, start_date, end_date, discord_id])

    async with (
        database_connection() as conn,
        conn.cursor() as cur,
    ):
        command = f"""
        WITH
            results AS (
                SELECT
                    f.format_name,
                    archetype_played,
                    wins,
                    losses,
                    draws
                FROM
                    full_standings fs
                    LEFT JOIN unique_archetypes ua ON UPPER(ua.player_name) = UPPER(fs.player_name)
                    AND ua.event_id = fs.event_id
                    LEFT JOIN events e ON e.id = fs.event_id
                    LEFT JOIN formats f ON e.format_id = f.id
                    INNER JOIN player_names pn ON pn.discord_id = e.discord_id
                    AND upper(pn.player_name) = upper(fs.player_name)
                WHERE
                    pn.submitter_id = %s
                    {format_filter}
                    AND e.game_id = %s
                    AND e.event_date BETWEEN %s AND %s
                    AND e.discord_id = %s
            ),
            ranked AS (
                (
                    SELECT
                        '1' AS rank,
                        format_name,
                        'Overall' AS archetype_played,
                        sum(wins) AS wins,
                        sum(losses) AS losses,
                        sum(draws) AS draws
                    FROM
                        results
                    GROUP BY
                        format_name
                )
                UNION ALL
                (
                    SELECT
                        '2' AS rank,
                        format_name,
                        COALESCE(archetype_played, 'Unkonwn') AS archetype_played,
                        sum(wins) AS wins,
                        sum(losses) AS losses,
                        sum(draws) AS draws
                    FROM
                        results
                    GROUP BY
                        format_name,
                        archetype_played
                    ORDER BY
                        sum(wins) + sum(losses) + sum(draws) DESC
                )
                ORDER BY
                    rank
            )
        SELECT
            {f'format_name,' if not format else ''}
            archetype_played,
            wins,
            losses,
            draws,
            ROUND(100.0 * wins / (wins + losses + draws), 2) AS win_percent
        FROM
            ranked
        """

        await cur.execute(command, parameters)
        rows = await cur.fetchall()
        return rows


async def GetTopPlayerData(
    store: Store,
    game: Game | None,
    format: Format | None,
    start_date: date,
    end_date: date,
) -> list[TopPlayers]:
    format_filter = "AND e.format_id = %s" if format else ""
    game_filter = "AND e.game_id = %s" if game else ""
    parameters: list[object] = [start_date, end_date]
    if format:
        parameters.append(format.id)
    if game:
        parameters.append(game.id)
    parameters.append(store.discord_id)

    async with (
        database_connection() as conn,
        conn.cursor(row_factory=class_row(TopPlayers)) as cur,
    ):
        command = f"""
        WITH
            X AS (
                SELECT
                    fs.event_id,
                    INITCAP(player_name) AS player_name,
                    wins,
                    losses,
                    draws
                FROM
                    full_standings fs
                    INNER JOIN events e ON fs.event_id = e.id
                    INNER JOIN stores_view s ON e.discord_id = s.discord_id
                WHERE
                    e.event_date BETWEEN %s AND %s
                    {format_filter}
                    {game_filter}
                    AND s.discord_id = %s
            ),
            RANKED AS (
                SELECT
                    ROW_NUMBER() OVER () AS rank,
                    player_name,
                    (3 * SUM(wins) + SUM(draws)) AS points,
                    ROUND(
                        100.0 * SUM(wins) / (SUM(wins) + SUM(losses) + SUM(draws)),
                        2
                    ) AS win_percent
                FROM
                    X
                GROUP BY
                    player_name
                ORDER BY
                    points DESC,
                    win_percent DESC,
                    player_name
            )
            SELECT
                ROW_NUMBER() OVER () AS rank,
                player_name,
                points,
                win_percent
            FROM
                RANKED
            LIMIT
                CEIL(
                    .5 * (
                        SELECT
                            AVG(participants) AS average_participants
                        FROM
                            (
                                SELECT
                                    count(*) AS participants
                                FROM
                                    X
                                GROUP BY
                                    event_id
                            )
                    )
                )
        """

        await cur.execute(command, parameters)
        rows = await cur.fetchall()
        return rows
