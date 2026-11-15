from custom_errors import KnownError
from tuple_conversions import DataConverted


def EnsureConvertedResults(data: DataConverted) -> None:
    if not data.pairings_data and not data.standings_data:
        raise KnownError(
            "No usable event results were found in the submitted data. "
            "Check the input and try again."
        )
