from typing import Any

from discord import Interaction
from discord.ext import commands

from custom_errors import KnownError
from data.event_data import CompleteEvent, UpdateEventDetails
from services.add_results_services import (
    AddPairingResults,
    AddStandingResults,
    ReplacePairingResults,
)
from application.event_data_submission import save_submission_results
from services.event_submission_notifications import NotifyNewEventSubmission
from services.staged_source_cleanup_service import DiscardStagedSourceFiles
from services.submit_data_review_service import (
    BuildDataModal,
    BuildDataReview,
    SubmitDataModal,
)
from tuple_conversions import (
    DataConverted,
    Event,
    Format,
    Game,
    Store,
    ViewButtonEnum,
)
from views.confirm_data import ConfirmData

async def SaveDataSubmission(
    event: Event,
    data: DataConverted,
    submitter_id: int,
) -> Event:
    return await save_submission_results(
        event,
        data,
        submitter_id,
        update_event_details=UpdateEventDetails,
        add_standing_results=AddStandingResults,
        add_pairing_results=AddPairingResults,
        replace_pairing_results=ReplacePairingResults,
    )


async def _request_data_confirmation(
    modal: SubmitDataModal,
    event: Event,
    input_type: int,
    store: Store,
    game: Game,
    format: Format,
) -> tuple[ConfirmData, bool, Any]:
    output, view = BuildDataReview(
        data=modal.converted_data,
        event=event,
        input_type=input_type,
        store=store,
        game=game,
        format=format,
    )
    for message in output:
        await modal.interaction.followup.send(message, ephemeral=True)
    review_message = await modal.interaction.followup.send(
        "Please select continue if the data is accurate",
        ephemeral=True,
        view=view,
    )
    timed_out = await view.wait()
    return view, timed_out, review_message


async def SubmitEventDataWorkflow(
    bot: commands.Bot,
    interaction: Interaction,
    store: Store,
    game: Game,
    format: Format,
    event: Event,
    input_type: int,
    active_interaction: Interaction,
    submitter_id: int,
    is_new_event: bool,
) -> None:
    modal = None
    while True:
        if modal is None:
            modal = BuildDataModal(input_type, event, store, game, format)
            await active_interaction.response.send_modal(modal)
        modal_timed_out = await modal.wait()
        if modal_timed_out:
            DiscardStagedSourceFiles(modal.converted_data)
            await active_interaction.followup.send(
                "Data entry timed out. No data from this step was added to "
                "the event results.",
                ephemeral=True,
            )
            return

        if getattr(modal, "conversion_failed", False) is True:
            DiscardStagedSourceFiles(modal.converted_data)
            return

        data = modal.converted_data
        view, confirmation_timed_out, review_message = (
            await _request_data_confirmation(
                modal, event, input_type, store, game, format
            )
        )
        if confirmation_timed_out:
            DiscardStagedSourceFiles(data)
            await review_message.edit(
                content=(
                    "Confirmation timed out. This submission was not added "
                    "to the event results."
                ),
                view=None,
            )
            return

        confirm_response = view.action
        active_interaction = view.interaction
        if confirm_response == ViewButtonEnum.Cancel.value:
            DiscardStagedSourceFiles(data)
        if not active_interaction:
            raise KnownError("No interaction found after confirmation")

        if confirm_response == ViewButtonEnum.Cancel.value:
            await active_interaction.response.edit_message(
                content="Data submission for this round canceled!",
                view=None,
            )
            break

        saved_event = await SaveDataSubmission(event, data, submitter_id)
        if isinstance(saved_event, Event):
            event = saved_event

        if confirm_response in (
            ViewButtonEnum.DoneComplete.value,
            ViewButtonEnum.DoneIncomplete.value,
        ):
            if confirm_response == ViewButtonEnum.DoneComplete.value:
                await CompleteEvent(event.id)

            if is_new_event:
                await NotifyNewEventSubmission(bot, interaction, store, event)
            break

        modal = view.next_modal
