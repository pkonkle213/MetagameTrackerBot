import logging

from custom_errors import KnownError
from data.claim_result_data import GetEventReportedPercentage, UpdateEvent
from services.event_reporting_progress_presentation_service import (
    BuildEventReportingProgressMessages,
)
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

        event_details = None
        if target_update >= 4 and event.is_complete:
            event_details = await OneEventDetails(event)
        followup, final = BuildEventReportingProgressMessages(
            event, percent_reported, target_update, event_details
        )
    return followup, final, updates_counted
