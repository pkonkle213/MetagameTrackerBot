from output_builder import BuildTableOutput
from services.one_event_details import OneEventDetails
from tuple_conversions import Event


async def BuildEventReportingProgressMessages(
    event: Event,
    percent_reported: float,
    target_update: int,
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
    table = await OneEventDetails(event)
    final = BuildTableOutput(table.title, table.headers, table.data)
    return followup, final
