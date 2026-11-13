from custom_errors import KnownError
from data.data_hubs_data import GetAllHubs
from discord_messages import MessageChannel, MessageUser
from tuple_conversions import Event
from discord.ext import commands
from settings import PHILID, BOTGUILDID, ERRORCHANNELID

async def MessageHubs(
  bot: commands.Bot,
  event: Event,
  message:str = ''
) -> None:
  """Sends a message to the hubs that a new event has been added"""
  try:
    hubs = await GetAllHubs(event)
    for hub in hubs:
      try:
        await MessageChannel(bot, message, hub.discord_id, hub.channel_id)
      except Exception as e:
        await MessageChannel(bot, str(e), BOTGUILDID, ERRORCHANNELID)
        await MessageUser(bot, f"Error messaging hub {hub.discord_id}: {e}", PHILID)
  except KnownError as e:
    return