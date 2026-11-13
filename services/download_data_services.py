import csv
from datetime import date
from io import BytesIO, StringIO
from typing import Any

from discord import File

from custom_errors import KnownError
from tuple_conversions import InteractionObjects, Store
from services.date_functions import BuildDateRange, FormatDateRange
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
        header = [
            "GAME",
            "FORMAT",
            "DATE",
            "PLAYER_NAME",
            "ARCHETYPE_PLAYED",
            "WINS",
            "LOSSES",
            "DRAWS",
        ]
        files.append(
            ConvertRowsToFile(participant_data, "MyStoreParticipantData", header)
        )
        message += " Participant data is attached."

    round_data = await GetStorePairingData(
        objects.store, objects.game, objects.format, date_start, date_end
    )
    if len(round_data) != 0:
        header = [
            "GAME",
            "FORMAT",
            "DATE",
            "ROUND",
            "PLAYER_NAME",
            "ARCHETYPE_PLAYED",
            "OPPONENT_NAME",
            "OPPONENT_ARCHETYPE",
            "RESULT",
        ]
        files.append(ConvertRowsToFile(round_data, "MyStoreRoundByRoundData", header))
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
        header = [
            "GAME",
            "FORMAT",
            "DATE",
            "ARCHETYPE_PLAYED",
            "WINS",
            "LOSSES",
            "DRAWS",
        ]
        files.append(ConvertRowsToFile(participant_data, "MyEventResultsData", header))

    round_data = await GetPlayerPairingData(
        objects.store, objects.game, objects.format, date_start, date_end, user_id
    )
    if len(round_data) != 0:
        header = [
            "GAME",
            "FORMAT",
            "DATE",
            "ROUND",
            "ARCHETYPE_PLAYED",
            "OPPONENT_ARCHETYPE",
            "RESULT",
        ]
        files.append(ConvertRowsToFile(round_data, "MyRoundByRoundData", header))

    return message, files


def ConvertRowsToFile(
    data: list[Any], filename: str, header: list[str]
) -> File:
    output = StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(data)
    content = output.getvalue().encode("utf-8")
    return File(BytesIO(content), filename=f"{filename}.csv")
