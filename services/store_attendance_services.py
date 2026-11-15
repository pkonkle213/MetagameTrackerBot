from services.date_functions import BuildDateRange, FormatDateRange
from data.store_attendance_data import GetStoreAttendance, GetHubAttendance
from services.command_error_service import KnownError
from services.store_attendance_presentation_service import (
    BuildHubAttendanceReport,
    BuildStoreAttendanceReport,
)
from tuple_conversions import InteractionObjects, OutputToBuild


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
        data = await GetStoreAttendance(
            objects.store,
            objects.game,
            objects.format,
            date_start,
            date_end,
        )
        return BuildStoreAttendanceReport(
            objects.game,
            objects.format,
            display_start,
            display_end,
            data,
        )
    if objects.hub is None:
        raise KnownError("No store, hub, game, or region found")
    data = await GetHubAttendance(
        objects.hub,
        objects.region,
        objects.game,
        objects.format,
        date_start,
        date_end,
    )
    return BuildHubAttendanceReport(
        objects.format,
        display_start,
        display_end,
        data,
    )
