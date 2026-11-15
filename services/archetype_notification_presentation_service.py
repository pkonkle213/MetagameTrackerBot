from discord import Interaction

from tuple_conversions import Event, PlayerArchetype


def BuildMessage(
    interaction: Interaction, event: Event, archetypes: list[PlayerArchetype]
) -> str:
    message_parts = ["```"]
    message_parts.append(
        f"Submitter Username: {interaction.user.display_name} ({interaction.user.id})"
    )
    for archetype in archetypes:
        message_parts.append(f"Archetype submitted: {archetype.archetype_played}")
        message_parts.append(f"For player name: {archetype.player_name}")
    message_parts.append(f"For event name: {event.event_name}")
    message_parts.append(
        f"From Discord: {interaction.guild.name} ({interaction.guild.id})"
    )
    message_parts.append("```")
    return "\n".join(message_parts)
