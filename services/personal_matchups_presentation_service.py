from discord import Embed

from tuple_conversions import (
    OpponentArchetype,
    PersonalArchetype,
    PersonalMatchupRows,
)


def BuildPersonalMatchups(
    matchups: list[PersonalMatchupRows],
) -> list[PersonalArchetype]:
    """Group flat matchup rows by the player's archetype."""
    active_archetype = 0
    new_matchups: list[PersonalArchetype] = []
    for row in matchups:
        opponent = OpponentArchetype(
            row.opponent_archetype, row.total_matches, row.win_percent
        )
        if row.player_archetype_rank != active_archetype:
            active_archetype = max(active_archetype, row.player_archetype_rank)
            new_matchups.append(
                PersonalArchetype(
                    row.player_archetype,
                    [opponent],
                )
            )
        else:
            new_matchups[active_archetype - 1].matchups.append(opponent)

    return new_matchups


def BuildMatchupsOutput(archetypes: list[PersonalArchetype]) -> list[Embed]:
    """Render grouped matchup data as Discord embeds."""
    archetype_output: list[Embed] = []
    for archetype in archetypes:
        title = f"{archetype.archetype} - Win Percentages"
        description = [
            f"{matchup.archetype_name} - {matchup.win_percent}% "
            f"({matchup.total_matches} match"
            f"{'es' if matchup.total_matches > 1 else ''})"
            for matchup in archetype.matchups
        ]
        archetype_output.append(
            Embed(title=title, description="\n".join(description))
        )

    return archetype_output
