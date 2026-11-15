from tuple_conversions import Format, Game, OutputToBuild


def BuildStoreAttendanceReport(
    game: Game,
    format: Format | None,
    display_start: str,
    display_end: str,
    data: list[tuple],
) -> OutputToBuild:
    subject = format.format_name.title() if format else game.game_name.title()
    title = f"{subject} attendance from {display_start} to {display_end}"
    headers = ["Date", "Event Name", "Players"]
    if format is None:
        headers.insert(1, "Format")
    return OutputToBuild(title, headers, data)


def BuildHubAttendanceReport(
    format: Format | None,
    display_start: str,
    display_end: str,
    data: list[tuple],
) -> OutputToBuild:
    headers = ["Date", "Event Name", "Players"]
    if format is None:
        headers.insert(1, "Format")
    headers.insert(1, "Store")
    title = f"Attendance from {display_start} to {display_end}"
    return OutputToBuild(title, headers, data)
