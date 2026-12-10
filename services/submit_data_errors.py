import logging

import pandas as pd
from discord import Interaction

from custom_errors import KnownError
from tuple_conversions import DataConverted, Pairing

logger = logging.getLogger(__name__)


def EnsureConvertedResults(data: DataConverted) -> None:
    if not data.pairings_data and not data.standings_data:
        raise KnownError(
            "No usable event results were found in the submitted data. "
            "Check the input and try again."
        )
    if data.pairings_data:
        EnsureValidPairings(data.pairings_data)


def EnsureValidPairings(pairings: list[Pairing]) -> None:
    """Reject self-pairings and players listed more than once in a round."""
    players_by_round: dict[int, set[str]] = {}
    violations: list[str] = []

    for pairing in pairings:
        player1 = " ".join(pairing.player1_name.split()).casefold()
        player2 = " ".join(pairing.player2_name.split()).casefold()

        if player1 and player1 == player2 and player1 != "bye":
            violations.append(
                f"Round {pairing.round_number}: "
                f"{pairing.player1_name} is paired against themselves."
            )
            continue

        seen_players = players_by_round.setdefault(pairing.round_number, set())
        for player_name, normalized_name in (
            (pairing.player1_name, player1),
            (pairing.player2_name, player2),
        ):
            if not normalized_name or normalized_name == "bye":
                continue
            if normalized_name in seen_players:
                violations.append(
                    f"Round {pairing.round_number}: {player_name} appears more "
                    "than once."
                )
            else:
                seen_players.add(normalized_name)

    if violations:
        raise KnownError(
            "Invalid pairings. Each player can appear only once per round and "
            "cannot be paired against themselves: "
            + " ".join(violations)
            + " Correct the data and submit it again."
        )


def _failure_message(error: Exception, input_type: str) -> str:
    if isinstance(error, KnownError):
        reason = error.message
    elif isinstance(error, UnicodeError):
        reason = "The file must use UTF-8 text encoding."
    elif isinstance(error, pd.errors.ParserError):
        reason = "The CSV could not be read. Check its formatting and try again."
    elif isinstance(error, IndexError):
        reason = (
            "The submitted data or CSV filename is incomplete or incorrectly "
            "formatted. Check it and try again."
        )
    elif isinstance(error, ValueError):
        reason = (
            "The submitted data or CSV filename contains an invalid value. "
            "Check it and try again."
        )
    else:
        logger.error(
            "Unexpected error processing %s event data",
            input_type,
            exc_info=(type(error), error, error.__traceback__),
        )
        reason = "An unexpected error occurred. Please try again."

    return (
        f"Could not process your {input_type} submission: {reason} "
        "No event results were saved."
    )


async def ReportSubmissionFailure(
    interaction: Interaction, error: Exception, input_type: str
) -> None:
    message = _failure_message(error, input_type)
    try:
        await interaction.followup.send(message, ephemeral=True)
    except Exception:
        logger.exception("Failed to notify the submitter about a %s error", input_type)
