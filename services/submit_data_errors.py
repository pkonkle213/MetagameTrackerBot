import logging

from discord import Interaction

from services.submission_error_presentation_service import (
    BuildSubmissionFailurePresentation,
)

logger = logging.getLogger(__name__)


async def ReportSubmissionFailure(
    interaction: Interaction, error: Exception, input_type: str
) -> None:
    presentation = BuildSubmissionFailurePresentation(error, input_type)
    if presentation.unexpected:
        logger.error(
            "Unexpected error processing %s event data",
            input_type,
            exc_info=(type(error), error, error.__traceback__),
        )
    try:
        await interaction.followup.send(presentation.message, ephemeral=True)
    except Exception:
        logger.exception("Failed to notify the submitter about a %s error", input_type)
