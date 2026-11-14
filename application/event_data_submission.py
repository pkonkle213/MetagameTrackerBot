"""Application rules for preparing an event selected for data submission."""

from collections.abc import Awaitable, Callable
from datetime import date

from custom_errors import KnownError
from tuple_conversions import DataConverted, Event, Pairing, Standing

CreateEvent = Callable[[Event, int], Awaitable[int | None]]
UpdateEventDetails = Callable[[int, str, date, int], Awaitable[bool]]
AddStandingResults = Callable[[Event, list[Standing], int], Awaitable[list[Standing]]]
AddPairingResults = Callable[[Event, list[Pairing], int], Awaitable[list[Pairing]]]
ReplacePairingResults = Callable[[Event, list[Pairing], int], Awaitable[None]]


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


async def save_submission_results(
    event: Event,
    data: DataConverted,
    submitter_id: int,
    *,
    update_event_details: UpdateEventDetails,
    add_standing_results: AddStandingResults,
    add_pairing_results: AddPairingResults,
    replace_pairing_results: ReplacePairingResults,
) -> Event:
    """Persist converted event details and standings or pairings."""
    if (
        data.event_name is not None
        and data.event_date is not None
        and data.custom_event_id is not None
    ):
        updated = await update_event_details(
            event.id, data.event_name, data.event_date, data.custom_event_id
        )
        if not updated:
            raise KnownError("Unable to update event details.")
        event = event._replace(
            event_name=data.event_name,
            event_date=data.event_date,
            custom_event_id=data.custom_event_id,
        )

    if data.standings_data:
        await add_standing_results(event, data.standings_data, submitter_id)
    elif data.pairings_data:
        if data.replace_pairings:
            await replace_pairing_results(event, data.pairings_data, submitter_id)
        else:
            await add_pairing_results(event, data.pairings_data, submitter_id)
    return event
