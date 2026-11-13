from data.elimination_rounds_data import GetEliminationPairings, GetEliminationStandings
from custom_errors import KnownError
from tuple_conversions import (
    Event,
    ReportedAsEnum,
    EliminationPairings,
    EliminationStandings,
)


async def GetEliminationRoundData(event: Event) -> str:
    title = f"{event.event_date.strftime('%m/%d/%Y')} - {event.event_name}'s Top 8:"
    output = ""

    # If the selected tournament is submitted via standings, obtain the top 8 that way
    if event.reported_as == ReportedAsEnum.Standings.value:
        data = await GetEliminationStandings(event)
        output = await BuildEliminationStandingOutput(data)

    # If the selected tournament is submitted via pairings, obtain the top 8 that way
    elif event.reported_as == ReportedAsEnum.Pairings.value:
        data = await GetEliminationPairings(event)
        output = BuildEliminationPairingOutput(data)

    output = f"```{title}\n{output}```"

    return output


# TODO: Test this, as I'm not sure if the lines work like this.
def BuildEliminationStandingOutput(data: list[EliminationStandings]) -> str:
    """Builds the output for the elimination rounds when the event is submitted via standings"""
    sections: list[str] = []
    if not data:
        return ""

    sections.append(f"Winner:\n  {data[0][0]}")
    if len(data) > 1:
        sections.append(f"Runner Up:\n  {data[1][0]}")
    if len(data) > 2:
        semifinalists = "\n".join(f"  {row[0]}" for row in data[2:4])
        sections.append(f"Semifinalists:\n{semifinalists}")
    if len(data) > 4:
        quarterfinalists = "\n".join(f"  {row[0]}" for row in data[4:8])
        sections.append(f"Quarterfinalists:\n{quarterfinalists}")

    return "\n\n".join(sections)


def BuildEliminationPairingOutput(data: list[EliminationPairings]) -> str:
    """Builds the output for the elimination rounds when the event is submitted via pairings"""
    if len(data) > 3:
        return Top8(data)
    return Top4(data)


def Top8(data: list[tuple[int, str, int, str, int]]) -> str:
    """Format complete top-eight pairing outcomes."""
    if len(data) == 7:
        sections = [
            _BuildMatchSection("Finals", data[:1]),
            _BuildMatchSection("Semifinals", data[1:3]),
            _BuildMatchSection("Quarterfinals", data[3:]),
        ]
    elif len(data) == 6:
        sections = [
            _BuildMatchSection("Semifinals", data[:2]),
            _BuildMatchSection("Quarterfinals", data[2:]),
        ]
    elif len(data) == 4:
        sections = [_BuildMatchSection("Quarterfinals", data)]
    else:
        raise KnownError("Unable to format this top-eight pairing bracket.")

    return "\n" + "\n\n".join(sections)


def Top4(data: list[tuple[int, str, int, str, int]]) -> str:
    """Format complete top-four pairing outcomes."""
    if len(data) == 3:
        sections = [
            _BuildMatchSection("Finals", data[:1]),
            _BuildMatchSection("Semifinals", data[1:]),
        ]
    elif len(data) == 2:
        sections = [_BuildMatchSection("Semifinals", data)]
    else:
        raise KnownError("Unable to format this top-four pairing bracket.")

    return "\n" + "\n\n".join(sections)


def _BuildMatchSection(
    title: str, matches: list[tuple[int, str, int, str, int]]
) -> str:
    return f"{title}:\n" + "\n".join(
        f"  {_FormatMatchOutcome(match)}" for match in matches
    )


def _FormatMatchOutcome(match: tuple[int, str, int, str, int]) -> str:
    _round_number, player_one, wins_one, player_two, wins_two = match
    if wins_one == wins_two:
        return f"{player_one} drew with {player_two}"
    if wins_one > wins_two:
        return f"{player_one} defeated {player_two}"
    return f"{player_two} defeated {player_one}"
