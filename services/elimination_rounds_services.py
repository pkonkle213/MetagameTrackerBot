from data.elimination_rounds_data import GetEliminationPairings, GetEliminationStandings
from services.elimination_rounds_presentation_service import (
    BuildEliminationPairingOutput,
    BuildEliminationStandingOutput,
)
from tuple_conversions import Event, ReportedAsEnum


async def GetEliminationRoundData(event: Event) -> str:
    title = f"{event.event_date.strftime('%m/%d/%Y')} - {event.event_name}'s Top 8:"
    output = ""

    # If the selected tournament is submitted via standings, obtain the top 8 that way
    if event.reported_as == ReportedAsEnum.Standings.value:
        data = await GetEliminationStandings(event)
        output = BuildEliminationStandingOutput(data)

    # If the selected tournament is submitted via pairings, obtain the top 8 that way
    elif event.reported_as == ReportedAsEnum.Pairings.value:
        data = await GetEliminationPairings(event)
        output = BuildEliminationPairingOutput(data)

    output = f"```{title}\n{output}```"

    return output
