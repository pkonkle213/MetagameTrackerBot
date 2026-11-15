from datetime import date
from typing import Any

from discord import File

from services.date_functions import FormatDateRange
from services.download_file_service import (
    PLAYER_ROUND_REPORT,
    PLAYER_STANDING_REPORT,
    STORE_PARTICIPANT_REPORT,
    STORE_ROUND_REPORT,
    ConvertRowsToFile,
)
from tuple_conversions import Store


def _BuildDownloadMessage(store: Store, date_start: date, date_end: date) -> str:
    name = store.store_name if store.store_name else store.discord_name
    display_start, display_end = FormatDateRange(date_start, date_end)
    return (
        f"Here is the data for {name.title()} between "
        f"{display_start} and {display_end}:"
    )


def BuildStoreDownloadOutput(
    store: Store,
    date_start: date,
    date_end: date,
    participant_data: list[Any],
    round_data: list[Any],
) -> tuple[str, list[File]]:
    message = _BuildDownloadMessage(store, date_start, date_end)
    files: list[File] = []

    if participant_data:
        files.append(ConvertRowsToFile(participant_data, STORE_PARTICIPANT_REPORT))
        message += " Participant data is attached."

    if round_data:
        files.append(ConvertRowsToFile(round_data, STORE_ROUND_REPORT))
        message += " Round by round data is attached."

    return message, files


def BuildPlayerDownloadOutput(
    store: Store,
    date_start: date,
    date_end: date,
    participant_data: list[Any],
    round_data: list[Any],
) -> tuple[str, list[File]]:
    message = _BuildDownloadMessage(store, date_start, date_end)
    files: list[File] = []

    if participant_data:
        files.append(ConvertRowsToFile(participant_data, PLAYER_STANDING_REPORT))

    if round_data:
        files.append(ConvertRowsToFile(round_data, PLAYER_ROUND_REPORT))

    return message, files
