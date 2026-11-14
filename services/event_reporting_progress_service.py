import logging

from custom_errors import KnownError
from data.claim_result_data import GetEventReportedPercentage, UpdateEvent
from output_builder import BuildTableOutput
from services.one_event_details import OneEventDetails
from tuple_conversions import Event

logger = logging.getLogger(__name__)


async def CheckEventPercentage(
    event: Event,
) -> tuple[str | None, list[str] | None, int]:
    """Update reported-progress milestones and build any resulting messages."""
    followup: str | None = None
    final: list[str] | None = None
    percent_reported = await GetEventReportedPercentage(event.id)
    if percent_reported is None:
        raise KnownError(f"Unable to get event {event.id}'s reported percentage")

    target_update = min(4, int(percent_reported * 4))
    updates_counted = max(0, target_update - event.last_update)
    logger.debug(
        "Calculated event reporting milestone",
        extra={
            "event_id": event.id,
            "target_update": target_update,
            "updates_counted": updates_counted,
        },
    )

    if updates_counted:
        for _ in range(updates_counted):
            updated_event_id = await UpdateEvent(event.id, target_update)
            if updated_event_id is None:
                raise KnownError(f"Unable to update event {event.id}")

        str_date = event.event_date.strftime("%B %-d")
        if event.last_update + updates_counted < 4:
            followup = (
                f"Congratulations! {str_date}'s {event.event_name} is now "
                f"{percent_reported:.0%} reported!"
            )
        elif event.is_complete:
            followup = (
                f"Congratulations! {str_date}'s {event.event_name} is now fully "
                "reported! Thank you to all who reported their archetypes!"
            )
            table = await OneEventDetails(event)
            final = BuildTableOutput(table.title, table.headers, table.data)
    return followup, final, updates_counted
