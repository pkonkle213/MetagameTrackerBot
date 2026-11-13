from datetime import date

from services.date_functions import BuildDateRange, FormatDateRange
from data.store_attendance_data import GetStoreAttendance, GetHubAttendance
from services.command_error_service import KnownError
from tuple_conversions import (
    Format,
    Game,
    Hub,
    InteractionObjects,
    OutputToBuild,
    Region,
    Store,
)


async def _build_store_attendance_report(
    store: Store,
    game: Game,
    format: Format | None,
    date_start: date,
    date_end: date,
    display_start: str,
    display_end: str,
) -> OutputToBuild:
    data = await GetStoreAttendance(store, game, format, date_start, date_end)
    subject = format.format_name.title() if format else game.game_name.title()
    title = f"{subject} attendance from {display_start} to {display_end}"
    headers = ["Date", "Event Name", "Players"]
    if format is None:
        headers.insert(1, "Format")
    return OutputToBuild(title, headers, data)


async def _build_hub_attendance_report(
    hub: Hub,
    region: Region | None,
    game: Game,
    format: Format | None,
    date_start: date,
    date_end: date,
    display_start: str,
    display_end: str,
) -> OutputToBuild:
    data = await GetHubAttendance(hub, region, game, format, date_start, date_end)
    headers = ["Date", "Event Name", "Players"]
    if format is None:
        headers.insert(1, "Format")
    headers.insert(1, "Store")
    title = f"Attendance from {display_start} to {display_end}"
    return OutputToBuild(title, headers, data)


async def GetAttendance(
    objects: InteractionObjects | None, start_date: str, end_date: str
) -> OutputToBuild:
    """Build attendance output for the mapped game and store or hub scope."""
    if (
        objects is None
        or (objects.store is None and objects.hub is None)
        or objects.game is None
        or (objects.format is None and objects.region is None)
    ):
        raise KnownError("No store, hub, game, or region found")
    date_start, date_end = BuildDateRange(start_date, end_date, objects.format)
    display_start, display_end = FormatDateRange(date_start, date_end)

    if objects.store:
        return await _build_store_attendance_report(
            objects.store,
            objects.game,
            objects.format,
            date_start,
            date_end,
            display_start,
            display_end,
        )
    if objects.hub is None:
        raise KnownError("No store, hub, game, or region found")
    return await _build_hub_attendance_report(
        objects.hub,
        objects.region,
        objects.game,
        objects.format,
        date_start,
        date_end,
        display_start,
        display_end,
    )
