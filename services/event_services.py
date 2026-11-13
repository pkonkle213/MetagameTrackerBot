from custom_errors import KnownError
from discord import Interaction
from input_modals.submit_event_modal import SubmitEventModal
from tuple_conversions import Format, Game, Store, Event, ViewButtonEnum
from views.confirm_event import ConfirmEvent
from data.data_input_menus import GetEventTypes, GetPreviousEvents

# Name update: SelectOrCreateEvent
async def EventForData(
    interaction: Interaction,
    store: Store,
    game: Game,
    format: Format,
) -> tuple[Event | None, int | None, Interaction | None, bool]:
    event_types = await GetEventTypes(store.discord_id, game, format)
    previous_events = await GetPreviousEvents(store, game, format)
    modal = SubmitEventModal(store, game, format, event_types, previous_events)
    await interaction.response.send_modal(modal)
    if await modal.wait():
        raise KnownError("Event selection timed out. Please try again.")
    
    selected_event = modal.submitted_event
    data_submission_type = modal.data_submission_type
    if selected_event is None or data_submission_type is None:
        raise KnownError("No event or input type was selected.")

    input_type = data_submission_type

    #TODO: This could instead be a property of modal 
    if input_type == 1:
        input_name = "Manual"
    elif input_type == 2:
        input_name = "CSV"
    else:
        input_name = "Melee"

    if selected_event.event_type_id == 1:
        event_type_name = "Weekly"
    elif selected_event.event_type_id == 2:
        event_type_name = "Tournament"
    else:
        event_type_name = "League"

    event_output = f"""```
Event Name: {selected_event.event_name}
Event Date: {selected_event.event_date.strftime("%m/%d/%Y")}
Event Type: {event_type_name}
Data Submission Type: {input_name}```"""

    view = ConfirmEvent()
    await interaction.followup.send(
        f"{event_output}\nIs this correct?", view=view, ephemeral=True
    )
    if await view.wait():
        raise KnownError("Event confirmation timed out. No data was submitted.")

    if view.action == ViewButtonEnum.Cancel.value:
        return None, None, None, False
    if view.interaction is None:
        raise KnownError("Event confirmation was not received.")

    is_created = selected_event.id == 0
    return selected_event, input_type, view.interaction, is_created
