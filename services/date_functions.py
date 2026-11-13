from custom_errors import KnownError
from datetime import datetime, timedelta, date
import pytz
from tuple_conversions import Format

TIMEZONE = pytz.timezone("America/New_York")


def BuildDateRange(
    start_date: str, end_date: str, format: Format | None = None, weeks: int = 8
) -> tuple[date, date]:
    date_end = GetToday() if end_date == "" else ConvertToDate(end_date)
    date_start = GetStartDate(date_end, weeks)
    if start_date != "":
        date_start = ConvertToDate(start_date)
    elif format and format.last_ban_update and format.last_ban_update > date_start:
        date_start = format.last_ban_update
    if date_start > date_end:
        raise KnownError("The start date cannot be after the end date")
    return date_start, date_end


def FormatDateRange(date_start: date, date_end: date) -> tuple[str, str]:
    """Format dates without years only when both are in the current year."""
    date_format = (
        "%m/%d"
        if date_start.year == date_end.year == GetToday().year
        else "%m/%d/%Y"
    )
    return date_start.strftime(date_format), date_end.strftime(date_format)


def GetStartDate(end_date: date, weeks: int) -> date:
    start = end_date - timedelta(days=end_date.weekday()) - timedelta(weeks=weeks)
    return start


def GetDaysAgo(date: date, days: int) -> date:
    return date - timedelta(days=days)


def GetToday() -> date:
    return datetime.now(TIMEZONE).date()


def ConvertToDate(date: str) -> date:
    try:
        if date.count("/") == 1:
            date += "/" + str(GetToday().year)
        newDate = datetime.strptime(date, "%m/%d/%Y").date()
        return newDate
    except ValueError as error:
        raise KnownError(
            f'Unable to convert "{date}" to a date. Please use the format MM/DD/YYYY.'
        ) from error
