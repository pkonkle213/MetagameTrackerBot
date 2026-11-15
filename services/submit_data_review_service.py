from discord import Interaction

from custom_errors import KnownError
from input_modals.submit_csv_modal import SubmitCSVDataModal
from input_modals.submit_data_modal import SubmitManualDataModal
from input_modals.submit_melee_modal import SubmitMeleeDataModal
from services.submit_data_presentation_service import BuildReviewOutput
from services.submission_source_path_service import BuildFilePath
from tuple_conversions import (
    DataConverted,
    DataInputEnum,
    Event,
    Format,
    Game,
    ReportedAsEnum,
    Store,
)
from views.confirm_data import ConfirmData

SubmitDataModal = SubmitManualDataModal | SubmitCSVDataModal | SubmitMeleeDataModal


def BuildDataModal(
    input_type: int,
    event: Event,
    store: Store,
    game: Game,
    format: Format,
) -> SubmitDataModal:
    match input_type:
        case DataInputEnum.Manual.value:
            save_path = BuildFilePath(store, game, format, "ManualInput.txt")
            return SubmitManualDataModal(event, save_path)
        case DataInputEnum.CSV.value:
            save_path = BuildFilePath(store, game, format, "CSVInput.txt")
            return SubmitCSVDataModal(event, save_path)
        case DataInputEnum.Melee.value:
            save_path = BuildFilePath(store, game, format, "MeleeInput.txt")
            return SubmitMeleeDataModal(store, event, save_path)
        case _:
            raise KnownError("Unknown input type")


def BuildDataReview(
    data: DataConverted,
    event: Event,
    input_type: int,
    store: Store,
    game: Game,
    format: Format,
) -> tuple[list[str], ConfirmData]:
    output = BuildReviewOutput(data)
    next_modal = BuildDataModal(input_type, event, store, game, format)
    view = ConfirmData(
        next_modal=next_modal,
        is_standings=bool(data.standings_data),
    )

    if data.standings_data:
        output.append(
            f"\n:rotating_light::rotating_light:This is standings data and will "
            "limit the data used for other commands:rotating_light::rotating_light:"
        )

    if data.pairings_data and event.reported_as == ReportedAsEnum.Standings.value:
        output.append(
            f"\n:rotating_light::rotating_light:This will overwrite the standings "
            "data that exists for this event:rotating_light::rotating_light:"
        )

    return output, view
