import csv
from dataclasses import dataclass
from io import BytesIO, StringIO
from typing import Any

from discord import File


@dataclass(frozen=True)
class DownloadReport:
    filename: str
    headers: tuple[str, ...]


STORE_PARTICIPANT_REPORT = DownloadReport(
    "MyStoreParticipantData",
    ("GAME", "FORMAT", "DATE", "PLAYER_NAME", "ARCHETYPE_PLAYED", "WINS", "LOSSES", "DRAWS"),
)
STORE_ROUND_REPORT = DownloadReport(
    "MyStoreRoundByRoundData",
    (
        "GAME",
        "FORMAT",
        "DATE",
        "ROUND",
        "PLAYER_NAME",
        "ARCHETYPE_PLAYED",
        "OPPONENT_NAME",
        "OPPONENT_ARCHETYPE",
        "RESULT",
    ),
)
PLAYER_STANDING_REPORT = DownloadReport(
    "MyEventResultsData",
    ("GAME", "FORMAT", "DATE", "ARCHETYPE_PLAYED", "WINS", "LOSSES", "DRAWS"),
)
PLAYER_ROUND_REPORT = DownloadReport(
    "MyRoundByRoundData",
    (
        "GAME",
        "FORMAT",
        "DATE",
        "ROUND",
        "ARCHETYPE_PLAYED",
        "OPPONENT_ARCHETYPE",
        "RESULT",
    ),
)


def ConvertRowsToFile(
    data: list[Any], report: DownloadReport
) -> File:
    """Serialize tabular rows into a downloadable CSV file."""
    output = StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(report.headers)
    writer.writerows(data)
    content = output.getvalue().encode("utf-8")
    return File(BytesIO(content), filename=f"{report.filename}.csv")
