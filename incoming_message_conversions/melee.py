from dataclasses import dataclass
from typing import Any

from tuple_conversions import Pairing


@dataclass(frozen=True)
class MeleePairingsResult:
    pairings: list[Pairing]
    errors: list[str]
    archetypes: dict[str, str | None]


def MeleeJsonPairings(
    json_data: list[Any],
) -> MeleePairingsResult:
    data = []
    errors = []
    archetypes = {}

    for match in json_data:
        round_number = match["RoundNumber"]
        try:
            if match["TableNumber"]:
                pairing, player_archetypes = PairedMatch(match)
                archetypes = archetypes | player_archetypes
            else:
                pairing, player_archetypes = ByeMatch(match)
                archetypes = archetypes | player_archetypes

            data.append(pairing)
        except Exception as e:
            errors.append(f"Unable to parse round {round_number}, due to {e}")

    return MeleePairingsResult(data, errors, archetypes)


def ByeMatch(match: dict) -> tuple[Pairing, dict[str, str | None]]:
    p1name = match["Competitors"][0]["Team"]["Players"][0]["Name"]
    p1gw = match["Competitors"][0]["GameWinsAndGameByes"]
    p1archetype = DetermineAchetype(match["Competitors"][0])
    p2name = "Bye"
    p2gw = 0
    round_number = match["RoundNumber"]
    pairing = Pairing(
        round_number=round_number,
        player1_name=p1name,
        player2_name=p2name,
        player1_game_wins=p1gw,
        player2_game_wins=p2gw,
    )
    return pairing, {p1name: p1archetype}


def PairedMatch(match: dict) -> tuple[Pairing, dict[str, str | None]]:
    p1name = match["Competitors"][0]["Team"]["Players"][0]["Name"]
    p1gw = min(
        2,
        (
            match["Competitors"][0]["GameWins"]
            if match["Competitors"][0]["GameWins"]
            else 0
        ),
    )
    p1archetype = DetermineAchetype(match["Competitors"][0])

    p2name = match["Competitors"][1]["Team"]["Players"][0]["Name"]
    p2gw = min(
        2,
        (
            match["Competitors"][1]["GameWins"]
            if match["Competitors"][1]["GameWins"]
            else 0
        ),
    )
    p2archetype = DetermineAchetype(match["Competitors"][1])

    round_number = match["RoundNumber"]

    pairing = Pairing(
        round_number=round_number,
        player1_name=p1name,
        player2_name=p2name,
        player1_game_wins=p1gw,
        player2_game_wins=p2gw,
    )
    return pairing, {p1name: p1archetype, p2name: p2archetype}


def DetermineAchetype(competitor: dict) -> str | None:
    decklists = competitor["Decklists"]
    if len(decklists) == 0:
        return None

    name = decklists[0]["DecklistName"]
    return name
