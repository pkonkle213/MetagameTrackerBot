from dataclasses import dataclass

from infrastructure.database import database_connection


@dataclass(frozen=True)
class CommandAccessContext:
    is_store: bool
    is_hub: bool
    has_game: bool
    has_format: bool
    user_is_submitter: bool
    user_is_store: bool
    user_is_paid: bool
    store_is_paid: bool
    hub_is_paid: bool


async def _get_commands(
    context: CommandAccessContext,
    select_columns: str,
    *,
    filter_paid_access: bool,
) -> list[tuple[str, str | None]]:
    paid_filters = (
        """
            AND requires_paid_user <= %s
            AND requires_paid_store <= %s
            AND requires_paid_hub <= %s
        """
        if filter_paid_access
        else ""
    )
    command = f"""
        SELECT
            {select_columns}
        FROM
            commands
        WHERE
            is_enabled = TRUE
            AND CASE
                WHEN %s THEN store_use = TRUE
                WHEN %s THEN hub_use = TRUE
                ELSE TRUE
            END
            AND requires_game <= %s
            AND requires_format <= %s
            AND requires_mtstore_role <= %s
            AND requires_mtsubmitter_role <= %s
            {paid_filters}
        ORDER BY
            sort_order
    """
    parameters = [
        context.is_store,
        context.is_hub,
        context.has_game,
        context.has_format,
        context.user_is_store,
        context.user_is_submitter,
    ]
    if filter_paid_access:
        parameters.extend(
            [context.user_is_paid, context.store_is_paid, context.hub_is_paid]
        )

    async with (
        database_connection() as conn,
        conn.cursor() as cur,
    ):
        await cur.execute(command, parameters)
        return await cur.fetchall()


async def GetHereCommands(
    context: CommandAccessContext,
) -> list[tuple[str, str | None]]:
    return await _get_commands(
        context,
        """
            CASE
                WHEN command_group IS NULL THEN '/' || command_name
                ELSE '/' || command_group || ' ' || command_name
            END AS command_invoke,
            CASE
                WHEN requires_paid_user THEN 'Requires paid user'
                WHEN requires_paid_store THEN 'Requires paid store'
                WHEN requires_paid_hub THEN 'Requires paid hub'
                ELSE ' '
            END AS requirement
        """,
        filter_paid_access=False,
    )


async def GetUserCommands(
    context: CommandAccessContext,
) -> list[tuple[str, str | None]]:
    return await _get_commands(
        context,
        """
            CASE
                WHEN command_group IS NULL THEN '/' || command_name
                ELSE '/' || command_group || ' ' || command_name
            END AS command_invoke,
            description
        """,
        filter_paid_access=True,
    )
