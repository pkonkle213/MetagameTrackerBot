from discord import Interaction
from custom_errors import KnownError
from tuple_conversions import Hub, Region
from data.hubs_data import AddRegionMap

async def AddHubRegionMap(hub:Hub, interaction:Interaction, region:Region) -> str:
  mapping = await AddRegionMap(hub, interaction.channel_id, region)
  if mapping is None:
    raise KnownError("Failed to map region. Please try again later.")
  return  f'Success! This channel ({interaction.channel.name}) is now mapped to the {region.region_name} region'