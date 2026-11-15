from output_builder import BuildTableOutput
from tuple_conversions import DataConverted


def BuildReviewOutput(data: DataConverted) -> list[str]:
    output: list[str] = []
    if data.standings_data:
        output.extend(
            BuildTableOutput(
                "Data Received",
                ["Player Name", "Wins", "Losses", "Draws"],
                data.standings_data,
            )
        )
    if data.pairings_data:
        output.extend(
            BuildTableOutput(
                "Data Received",
                [
                    "Round",
                    "Player 1 Name",
                    "Player 1 Wins",
                    "Player 2 Wins",
                    "Player 2 Name",
                ],
                data.pairings_data,
            )
        )

    if data.errors:
        output.extend(f"\n`{error}`" for error in data.errors)

    if (
        data.event_name is not None
        and data.event_date is not None
        and data.custom_event_id is not None
    ):
        output.append(
            f"\nMelee event details: {data.event_name} "
            f"({data.event_date:%m/%d/%Y}, ID {data.custom_event_id})"
        )

    return output
