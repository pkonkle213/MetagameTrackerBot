from discord import DMChannel, GroupChannel, Interaction

from custom_errors import KnownError
from data.interaction_data import GetInteractionObjects
from tuple_conversions import InteractionObjects


async def GetObjectsFromInteraction(
    interaction: Interaction,
) -> InteractionObjects | None:
    channel = interaction.channel
    if (
        interaction.guild_id is None
        or channel is None
        or isinstance(channel, (DMChannel, GroupChannel))
    ):
        raise KnownError("No channel found")

    return await GetInteractionObjects(
        interaction.guild_id,
        channel.category_id,
        interaction.channel_id,
    )
