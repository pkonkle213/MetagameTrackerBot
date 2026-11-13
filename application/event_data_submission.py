"""Application rules for preparing an event selected for data submission."""

from collections.abc import Awaitable, Callable

from custom_errors import KnownError
from tuple_conversions import Event

CreateEvent = Callable[[Event, int], Awaitable[int | None]]


async def persist_event_if_new(
    event: Event,
    *,
    is_new_event: bool,
    submitter_id: int,
    create_event: CreateEvent,
) -> Event:
    """Persist a newly selected event and return its database-backed value."""
    if not is_new_event:
        return event

    event_id = await create_event(event, submitter_id)
    if event_id is None:
        raise KnownError("Unable to create event")
    return event._replace(id=event_id)
