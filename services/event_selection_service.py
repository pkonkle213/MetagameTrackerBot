from discord import Interaction

from custom_errors import KnownError
from input_modals.event_selector import EventSelector
from tuple_conversions import Event, Format, Game, Store, ViewButtonEnum
from views.confirm_event import ConfirmEvent


async def SelectEvent(
    interaction: Interaction, store: Store, game: Game, format: Format
) -> tuple[Event | None, Interaction | None]:
    """Select and confirm an event for a multi-step archetype submission."""
    selector = await EventSelector.create(store, game, format)
    await interaction.response.send_modal(selector)
    await selector.wait()

    if not selector.is_submitted:
        raise KnownError("Event selection was not submitted.")

    event = selector.event
    if event is None:
        raise KnownError("No event found.")

    confirmation = ConfirmEvent()
    await interaction.followup.send(
        f"You selected {event.event_date.strftime('%m/%d')} - "
        f"{event.event_name}. Is this correct?",
        view=confirmation,
        ephemeral=True,
    )
    await confirmation.wait()

    if confirmation.action == ViewButtonEnum.Cancel.value:
        return None, None
    if confirmation.action != ViewButtonEnum.Continue.value:
        raise KnownError("Event selection confirmation timed out.")
    if confirmation.interaction is None:
        raise KnownError("Event selection confirmation was not received.")

    return event, confirmation.interaction
