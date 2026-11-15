from output_builder import BuildTableOutput
from custom_errors import KnownError
from tuple_conversions import Event, OutputToBuild


def BuildEventReportingProgressMessages(
    event: Event,
    percent_reported: float,
    target_update: int,
    event_details: OutputToBuild | None,
) -> tuple[str | None, list[str] | None]:
    """Build the progress announcement and final report when applicable."""
    if target_update < 4:
        event_date = event.event_date.strftime("%B %-d")
        return (
            f"Congratulations! {event_date}'s {event.event_name} is now "
            f"{percent_reported:.0%} reported!",
            None,
        )

    if not event.is_complete:
        return None, None

    event_date = event.event_date.strftime("%B %-d")
    followup = (
        f"Congratulations! {event_date}'s {event.event_name} is now fully "
        "reported! Thank you to all who reported their archetypes!"
    )
    if event_details is None:
        raise KnownError("Event details are required for the final progress report")
    final = BuildTableOutput(
        event_details.title, event_details.headers, event_details.data
    )
    return followup, final
