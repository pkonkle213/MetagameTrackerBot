from discord import Attachment
from tuple_conversions import DataConverted, Event, Store
from services.submission_source_archive_service import (
    ArchiveCSVSourceFile,
    ArchiveManualSourceFile,
    ArchiveMeleeSourceFile,
)
from services.submission_source_path_service import BuildFilePath
from services.submission_data_conversion_service import (
    BuildManualSubmissionText,
    ConvertCSVSubmission,
    ConvertManualSubmission,
    ConvertMeleeTournamentSubmission,
)
from api_calls.melee_tournaments import GetMeleeTournamentData


async def ConvertAndUploadMeleeTournament(
    event: Event, melee_tournament_id: str, store: Store, file_path: str
) -> DataConverted:
    """Fetch and convert Melee pairings and, when available, event details."""
    tournament_data = await GetMeleeTournamentData(melee_tournament_id, store)
    converted = ConvertMeleeTournamentSubmission(event, tournament_data)
    staged_source_files = ArchiveMeleeSourceFile(
        tournament_data.pairings, file_path
    )
    return converted._replace(staged_source_files=staged_source_files)


async def ConvertAndUploadCSV(
    file_path: str, csv_file: Attachment
) -> DataConverted:
    """Takes in a CSV file and converts it to a list of Pairing or Standing objects"""
    csv_data = await csv_file.read()
    converted = ConvertCSVSubmission(csv_data, csv_file.filename)
    staged_source_files = ArchiveCSVSourceFile(csv_data, file_path)
    return converted._replace(staged_source_files=staged_source_files)


def ConvertAndUploadMessage(
    event: Event,
    save_path: str,
    data: str,
) -> DataConverted:
    submission = BuildManualSubmissionText(event, data)
    converted_data = ConvertManualSubmission(data)
    staged_source_files = ArchiveManualSourceFile(submission, save_path)

    return converted_data._replace(staged_source_files=staged_source_files)
