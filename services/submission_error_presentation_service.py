from dataclasses import dataclass

import pandas as pd

from custom_errors import KnownError


@dataclass(frozen=True)
class SubmissionFailurePresentation:
    message: str
    unexpected: bool


def BuildSubmissionFailurePresentation(
    error: Exception, input_type: str
) -> SubmissionFailurePresentation:
    if isinstance(error, KnownError):
        reason = error.message
        unexpected = False
    elif isinstance(error, UnicodeError):
        reason = "The file must use UTF-8 text encoding."
        unexpected = False
    elif isinstance(error, pd.errors.ParserError):
        reason = "The CSV could not be read. Check its formatting and try again."
        unexpected = False
    elif isinstance(error, IndexError):
        reason = (
            "The submitted data or CSV filename is incomplete or incorrectly "
            "formatted. Check it and try again."
        )
        unexpected = False
    elif isinstance(error, ValueError):
        reason = (
            "The submitted data or CSV filename contains an invalid value. "
            "Check it and try again."
        )
        unexpected = False
    else:
        reason = "An unexpected error occurred. Please try again."
        unexpected = True

    return SubmissionFailurePresentation(
        message=(
            f"Could not process your {input_type} submission: {reason} "
            "No event results were saved."
        ),
        unexpected=unexpected,
    )
