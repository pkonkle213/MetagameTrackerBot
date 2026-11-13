from discord import Interaction
from custom_errors import KnownError
from data.formats_data import AddFormatMap, GetFormatsByGameId
from tuple_conversions import Format


async def AddStoreFormatMap(interaction: Interaction, chosen_format: Format) -> str:
    discord_id = interaction.guild_id
    channel_id = interaction.channel_id
    if not discord_id or not channel_id:
        raise KnownError("No guild or channel found")

    saved = await AddFormatMap(discord_id, chosen_format.id, channel_id)
    if not saved:
        return "Unable to add format map to database"
    return f"Success! This channel ({interaction.channel}) is now mapped to {chosen_format.format_name.title()}"


async def GetFormatOptions(interaction: Interaction):
    objects = interaction.extras.get("db_object")
    if not objects or not objects.game:
        return None
    return await GetFormatsByGameId(objects.game)
