from data.store_attendance_data import GetStoreAttendanceGraph
from custom_errors import KnownError
from services.date_functions import BuildDateRange
from services.store_attendance_graph_renderer import BuildAttendanceGraphImage
from tuple_conversions import InteractionObjects


async def GetAttendanceGraph(
    objects: InteractionObjects | None,
    start_date: str | None,
    end_date: str | None,
) -> bytes:
    if not objects or not objects.store:
        raise KnownError("This command must be run in a store server.")
    date_start, date_end = BuildDateRange(
        start_date or "", end_date or "", weeks=52
    )
    game_configured = objects.game is not None
    format_configured = game_configured and objects.format is not None
    rows = await GetStoreAttendanceGraph(
        objects.store,
        objects.game,
        objects.format if format_configured else None,
        date_start,
        date_end,
    )
    if format_configured:
        subject = objects.format.format_name.title()
    elif objects.game:
        subject = f"{objects.game.game_name.title()} by format"
    else:
        subject = "Attendance by game"
    title = f"{objects.store.store_name} attendance: {subject}"
    return BuildAttendanceGraphImage(
        rows, title, game_configured, format_configured
    )
