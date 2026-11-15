"""Convert submitted source data into the application's event-data model."""

from datetime import datetime
import io

from custom_errors import KnownError
from api_calls.melee_tournaments import MeleeTournamentData
from data_translation import ConvertCSVToData, ConvertMessageToData
from incoming_message_conversions.melee import MeleeJsonPairings
import pandas as pd
import pytz

from tuple_conversions import DataConverted, Event


def ConvertCSVSubmission(csv_data: bytes, filename: str) -> DataConverted:
    """Parse and convert a CSV submission without archiving its source file."""
    df = pd.read_csv(
        io.StringIO(csv_data.decode("utf-8")), na_values=["FALSE", "False"]
    )
    if df is None or df.empty:
        raise KnownError("The file is empty or unreadable. Please try again.")

    filename_split = filename.split("-")
    round_number = (
        0 if filename_split[0].upper() == "STANDINGS" else int(filename_split[4])
    )
    submitted_data = ConvertCSVToData(df, round_number)
    custom_event_id = int(filename_split[2])

    return DataConverted(
        submitted_data.pairings_data,
        submitted_data.standings_data,
        submitted_data.errors,
        None,
        custom_event_id,
    )


def ConvertMeleeTournamentSubmission(
    event: Event, tournament_data: MeleeTournamentData
) -> DataConverted:
    """Convert fetched Melee pairings and any available event details."""
    conversion = MeleeJsonPairings(tournament_data.pairings)
    errors = conversion.errors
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

    return DataConverted(
        conversion.pairings,
        None,
        errors,
        conversion.archetypes,
        custom_event_id,
        (),
        event_name,
        event_date,
        tournament_data.event_details_error is not None,
    )


def BuildManualSubmissionText(event: Event, data: str) -> str:
    """Format the manual source text that is retained with a submission."""
    match event.event_type_id:
        case 1:
            event_type = "Weekly"
        case 2:
            event_type = "Tournament"
        case _:
            event_type = "League"

    return "\n".join(
        [
            f"Date: {event.event_date.strftime('%m/%d/%Y') if event.event_date else ''}",
            f"Name: {event.event_name}",
            f"Type: {event_type}",
            f"Message:\n{data}",
        ]
    )


def ConvertManualSubmission(data: str) -> DataConverted:
    """Convert manually entered event text without persisting the source."""
    return ConvertMessageToData(data)
