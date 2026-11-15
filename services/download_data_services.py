from discord import File

from custom_errors import KnownError
from tuple_conversions import InteractionObjects, Store
from services.date_functions import BuildDateRange
from data.download_data import (
    GetStoreStandingData,
    GetStorePairingData,
    GetPlayerPairingData,
    GetPlayerStandingData,
)
from services.download_presentation_service import (
    BuildPlayerDownloadOutput,
    BuildStoreDownloadOutput,
)


async def GetStoreData(
    objects: InteractionObjects | None, start_date: str, end_date: str
) -> tuple[str, list[File]]:
    if not objects or not objects.store:
        raise KnownError("No store found")

    date_start, date_end = BuildDateRange(start_date, end_date, objects.format)
    participant_data = await GetStoreStandingData(
        objects.store, objects.game, objects.format, date_start, date_end
    )
    round_data = await GetStorePairingData(
        objects.store, objects.game, objects.format, date_start, date_end
    )
    return BuildStoreDownloadOutput(
        objects.store, date_start, date_end, participant_data, round_data
    )


async def GetPlayerData(
    objects: InteractionObjects | None,
    user_id: int,
    start_date: str,
    end_date: str,
) -> tuple[str, list[File]]:
    if not objects or not objects.store:
        raise KnownError("No store found")

    date_start, date_end = BuildDateRange(start_date, end_date, objects.format)
    participant_data = await GetPlayerStandingData(
        objects.store, objects.game, objects.format, date_start, date_end, user_id
    )
    round_data = await GetPlayerPairingData(
        objects.store, objects.game, objects.format, date_start, date_end, user_id
    )
    return BuildPlayerDownloadOutput(
        objects.store, date_start, date_end, participant_data, round_data
    )
