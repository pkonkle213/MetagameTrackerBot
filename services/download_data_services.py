from datetime import date

from discord import File

from custom_errors import KnownError
from tuple_conversions import InteractionObjects, Store
from services.date_functions import BuildDateRange, FormatDateRange
from services.download_file_service import (
    PLAYER_ROUND_REPORT,
    PLAYER_STANDING_REPORT,
    STORE_PARTICIPANT_REPORT,
    STORE_ROUND_REPORT,
    ConvertRowsToFile,
)
from data.download_data import (
    GetStoreStandingData,
    GetStorePairingData,
    GetPlayerPairingData,
    GetPlayerStandingData,
)


def _BuildDownloadMessage(store: Store, date_start: date, date_end: date) -> str:
    name = store.store_name if store.store_name else store.discord_name
    display_start, display_end = FormatDateRange(date_start, date_end)
    return (
        f"Here is the data for {name.title()} between "
        f"{display_start} and {display_end}:"
    )


async def GetStoreData(
    objects: InteractionObjects | None, start_date: str, end_date: str
) -> tuple[str, list[File]]:
    if not objects or not objects.store:
        raise KnownError("No store found")

    date_start, date_end = BuildDateRange(start_date, end_date, objects.format)
    message = _BuildDownloadMessage(objects.store, date_start, date_end)
    files: list[File] = []

    participant_data = await GetStoreStandingData(
        objects.store, objects.game, objects.format, date_start, date_end
    )
    if len(participant_data) != 0:
        files.append(ConvertRowsToFile(participant_data, STORE_PARTICIPANT_REPORT))
        message += " Participant data is attached."

    round_data = await GetStorePairingData(
        objects.store, objects.game, objects.format, date_start, date_end
    )
    if len(round_data) != 0:
        files.append(ConvertRowsToFile(round_data, STORE_ROUND_REPORT))
        message += " Round by round data is attached."

    return message, files


async def GetPlayerData(
    objects: InteractionObjects | None,
    user_id: int,
    start_date: str,
    end_date: str,
) -> tuple[str, list[File]]:
    if not objects or not objects.store:
        raise KnownError("No store found")

    date_start, date_end = BuildDateRange(start_date, end_date, objects.format)
    message = _BuildDownloadMessage(objects.store, date_start, date_end)
    files: list[File] = []

    participant_data = await GetPlayerStandingData(
        objects.store, objects.game, objects.format, date_start, date_end, user_id
    )
    if len(participant_data) != 0:
        files.append(ConvertRowsToFile(participant_data, PLAYER_STANDING_REPORT))

    round_data = await GetPlayerPairingData(
        objects.store, objects.game, objects.format, date_start, date_end, user_id
    )
    if len(round_data) != 0:
        files.append(ConvertRowsToFile(round_data, PLAYER_ROUND_REPORT))

    return message, files
