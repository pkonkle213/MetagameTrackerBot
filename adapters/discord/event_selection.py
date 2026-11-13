"""Shared Discord event-selection interaction."""

from discord import Interaction

from custom_errors import KnownError
from input_modals.event_selector import EventSelector
from tuple_conversions import Event, Format, Game, Store


async def select_event(
    interaction: Interaction,
    *,
    store: Store,
    game: Game,
    format: Format,
) -> Event:
    """Show the event selector and return the selected event."""
    modal = await EventSelector.create(store, game, format)
    await interaction.response.send_modal(modal)
    await modal.wait()

    if not modal.is_submitted:
        raise KnownError("Modal was not submitted")
    return modal.event
