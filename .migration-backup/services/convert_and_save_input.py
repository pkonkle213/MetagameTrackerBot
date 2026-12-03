from api_calls.melee_tournaments import GetMeleeTournamentData
from incoming_message_conversions.melee import MeleeJsonPairings
from discord import Attachment, Interaction
from services.date_functions import GetToday
from tuple_conversions import Store, Format, Game, Event, DataConverted
from data_translation import ConvertCSVToData, ConvertMessageToData
from datetime import datetime
from custom_errors import KnownError
from services.object_storage_service import (
    ObjectMetadata,
    upload_bytes,
    upload_json,
    upload_string,
)
import pandas as pd
import pytz
import io


def BuildFilePath(
    store: Store, game: Game, format: Format, prev_filename: str = ""
) -> str:
    """Builds the file path for the file to be saved in App Storage"""
    timezone = pytz.timezone("US/Eastern")
    timestamp = datetime.now(timezone).strftime("%Y%m%d_%H%M%S")
    file_name = f"{timestamp}_{prev_filename}"

    store_name = store.store_name if store.store_name else store.discord_name
    store_folder = f"{store.discord_id} - {store_name}"

    game_name = game.game_name
    format_name = format.format_name
    today = GetToday()
    year = str(today.year)
    month = f"{today.month:02d}"
    day = f"{today.day:02d}"

    save_path = "/".join(
        [store_folder, game_name, format_name, year, month, day, file_name]
    )

    return save_path


def BuildDiscordSourceMetadata(interaction: Interaction) -> dict[str, str]:
    if interaction.guild_id is None or interaction.channel_id is None:
        raise KnownError("Source uploads must come from a Discord server channel.")
    return {
        "discord_user_id": str(interaction.user.id),
        "discord_channel_id": str(interaction.channel_id),
        "discord_guild_id": str(interaction.guild_id),
    }


async def ConvertAndUploadMeleeTournament(
    event,
    melee_tournament_id: str,
    store: Store,
    file_path: str,
    metadata: ObjectMetadata | None = None,
) -> DataConverted:
    """Fetch and convert Melee pairings and, when available, event details."""
    tournament_data = await GetMeleeTournamentData(melee_tournament_id, store)
    json_data = tournament_data.pairings

    data, errors, round_number, date, archetypes = MeleeJsonPairings(json_data)
    event_name = None
    event_date = None
    custom_event_id = event.custom_event_id
    if tournament_data.event_details is not None:
        details = tournament_data.event_details
        event_name = str(details["Name"])
        custom_event_id = int(details["ID"])
        date_string = str(details["LastPairDateTime"])
        event_datetime = datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        if event_datetime.tzinfo is None:
            event_datetime = pytz.utc.localize(event_datetime)
        event_date = event_datetime.astimezone(
            pytz.timezone("America/New_York")
        ).date()
    elif tournament_data.event_details_error:
        errors.append(
            "Melee event details could not be retrieved. Existing event details "
            "will be kept; refreshed pairings will replace the current pairings "
            "after confirmation."
        )

    staged_source_files = ()
    try:
        upload_json(json_data, file_path, metadata=metadata)
    except Exception as e:
        print("Tried to save JSON data to App Storage and failed.")
    else:
        staged_source_files = (file_path,)

    return DataConverted(
        data,
        None,
        errors,
        archetypes,
        custom_event_id,
        staged_source_files,
        event_name,
        event_date,
        tournament_data.event_details_error is not None,
    )


async def ConvertAndUploadCSV(
    event: Event,
    file_path: str,
    csv_file: Attachment,
    metadata: ObjectMetadata | None = None,
) -> DataConverted:
    """Takes in a CSV file and converts it to a list of Pairing or Standing objects"""
    csv_data = await csv_file.read()

    df = pd.read_csv(
        io.StringIO(csv_data.decode("utf-8")), na_values=["FALSE", "False"]
    )
    if df is None or df.empty:
        raise KnownError("The file is empty or unreadable. Please try again.")

    filename_split = csv_file.filename.split("-")
    if filename_split[0].upper() == "STANDINGS":
        round_number = 0
    else:
        round_number = int(filename_split[4])

    submitted_data = ConvertCSVToData(df, round_number)

    custom_event_id = int(filename_split[2])

    staged_source_files = ()
    try:
        upload_bytes(csv_data, file_path, metadata=metadata)
    except Exception as e:
        print("Tried to save CSV data to App Storage and failed.")
    else:
        staged_source_files = (file_path,)

    return DataConverted(
        submitted_data.pairings_data,
        submitted_data.standings_data,
        submitted_data.errors,
        None,
        custom_event_id,
        staged_source_files,
    )

    return event


def ConvertAndUploadMessage(
  event: Event,
  save_path: str,
  data: str,
  metadata: ObjectMetadata | None = None,
) -> DataConverted:
    match event.event_type_id:
        case 1:
            event_type = "Weekly"
        case 2:
            event_type = "Tournament"
        case _:
            event_type = "League"

    submission = "\n".join(
        [
            f"Date: {event.event_date.strftime('%m/%d/%Y') if event.event_date else ''}",
            f"Name: {event.event_name}",
            f"Type: {event_type}",
            f"Message:\n{data}",
        ]
    )

    converted_data = ConvertMessageToData(data)

    staged_source_files = ()
    try:
        upload_string(submission, save_path, metadata=metadata)
    except Exception as e:
        print("Tried to save message data to App Storage and failed.")
    else:
        staged_source_files = (save_path,)

    return converted_data._replace(staged_source_files=staged_source_files)
