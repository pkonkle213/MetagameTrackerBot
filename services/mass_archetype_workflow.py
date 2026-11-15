from discord import Interaction
from discord.ext import commands

from custom_errors import KnownError
from data.archetype_data import BulkAddArchetypes
from data.event_data import GetPlayersInEvent
from input_modals.event_selector import EventSelector
from input_modals.mass_archetype_modal import MassArchetypeSubmit
from output_builder import BuildTableOutput
from services.archetype_notification_service import NotifyArchetypeSubmission
from tuple_conversions import (
    Event,
    Format,
    Game,
    PlayerArchetype,
    Store,
    ViewButtonEnum,
)
from views.confirm_event import ConfirmEvent


async def SubmitMassArchetypes(
    bot: commands.Bot,
    interaction: Interaction,
    store: Store,
    game: Game,
    format: Format,
) -> None:
    """Coordinate selecting an event, reviewing player batches, and saving them."""
    event, active_interaction = await SelectEvent(
        interaction, store, game, format
    )
    if event is None:
        await interaction.followup.send("Canceled!", ephemeral=True)
        return

    players = await GetPlayersInEvent(event.id)
    if not players:
        raise KnownError("No players found for this event.")

    submitted_archetypes: list[PlayerArchetype] = []
    active_interaction = await SubmitArchetypeBatch(
        interaction, active_interaction, event, players, submitted_archetypes
    )
    if submitted_archetypes:
        await NotifyArchetypeSubmission(
            bot, interaction, event, submitted_archetypes, store, ""
        )

    if active_interaction is None:
        await interaction.followup.send("Canceled!", ephemeral=True)
        return

    await interaction.followup.send(
        "Mass archetype batch processing is complete.", ephemeral=True
    )


async def SelectEvent(
    interaction: Interaction, store: Store, game: Game, format: Format
) -> tuple[Event | None, Interaction | None]:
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


async def ConfirmArchetypeBatch(
    interaction: Interaction,
    new_archetypes: list[PlayerArchetype],
) -> Interaction | None:
    confirmation = ConfirmEvent()
    if new_archetypes:
        output = BuildTableOutput(
            "Please confirm the new archetypes:",
            ["Name", "Archetype"],
            new_archetypes,
        )
        for message in output:
            await interaction.followup.send(message, ephemeral=True)
        prompt = "Are these correct?"
    else:
        prompt = "No archetype changes were made in this batch. Continue?"

    await interaction.followup.send(prompt, view=confirmation, ephemeral=True)
    await confirmation.wait()

    if confirmation.action == ViewButtonEnum.Cancel.value:
        return None
    if confirmation.action != ViewButtonEnum.Continue.value:
        raise KnownError("Archetype batch confirmation timed out.")
    if confirmation.interaction is None:
        raise KnownError("Archetype batch confirmation was not received.")

    return confirmation.interaction


async def SubmitArchetypeBatch(
    interaction: Interaction,
    active_interaction: Interaction,
    event: Event,
    players: list[PlayerArchetype],
    submitted_archetypes: list[PlayerArchetype],
) -> Interaction | None:
    """Submit and confirm batches of five, recursively chaining fresh interactions."""
    batch = players[:5]
    remaining_players = players[5:]

    modal = MassArchetypeSubmit(batch)
    await active_interaction.response.send_modal(modal)
    await modal.wait()

    if not modal.is_submitted:
        return None
    if modal.interaction is None:
        raise KnownError("Archetype batch was not submitted.")

    next_interaction = await ConfirmArchetypeBatch(
        interaction, modal.new_archetypes
    )
    if next_interaction is None:
        return None

    if modal.new_archetypes:
        await BulkAddArchetypes(
            event,
            modal.new_archetypes,
            interaction.user.id,
            interaction.user.name,
            interaction.guild_id,
            interaction.guild.name if interaction.guild else "",
        )
        submitted_archetypes.extend(modal.new_archetypes)

    if remaining_players:
        return await SubmitArchetypeBatch(
            interaction,
            next_interaction,
            event,
            remaining_players,
            submitted_archetypes,
        )

    # The final Continue click has no next modal to acknowledge its interaction.
    await next_interaction.response.defer(ephemeral=True)
    return next_interaction
