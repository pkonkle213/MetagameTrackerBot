from tuple_conversions import InteractionObjects
from discord import Interaction
from custom_errors import KnownError
from data.map_claim_feed_data import AddClaimFeedMap


async def MapClaimFeed(
    interaction: Interaction, objects: InteractionObjects | None
) -> str:
    if not objects or not objects.store or not objects.game:
        raise KnownError("Unable to map claim feed. Please try again later.")

    if not interaction.guild_id or not interaction.channel_id:
        raise KnownError("Cannot map something that doesn't have a guild or a channel")

    mapped_feed = await AddClaimFeedMap(
        interaction.guild_id, interaction.channel_id, objects.game.id
    )
    if not mapped_feed:
        raise KnownError("Unable to map channel to archetype feed")

    return f"Archetype submission feed for {objects.game.game_name.title()} has been set to this channel ({interaction.channel.name})"
