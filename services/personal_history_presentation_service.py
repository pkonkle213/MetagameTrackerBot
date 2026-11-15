from output_builder import BuildTableOutput
from psycopg.rows import TupleRow

from tuple_conversions import InteractionObjects


def _BuildPersonalHistoryOutput(
    objects: InteractionObjects,
    headers: list[str],
    data: list[TupleRow],
) -> list[str]:
    """Format personal history rows for Discord."""
    if objects.hub:
        headers.insert(2, "Store Name")

    if not data:
        return ["No history found."]

    name = "You"
    if objects.hub:
        name = objects.hub.hub_name
    elif objects.store:
        name = objects.store.store_name

    return BuildTableOutput(f"Personal History for {name.title()}", headers, data)
