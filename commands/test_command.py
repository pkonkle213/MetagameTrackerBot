import logging

from discord import Interaction, app_commands
from discord.ext import commands

logger = logging.getLogger(__name__)


class TestCommand(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="test", description="testing")
    async def Test(self, interaction: Interaction):
        await interaction.response.defer(thinking=True, ephemeral=True)
        objects = interaction.extras.get("db_object")
        logger.debug("Test command database context available: %s", objects is not None)
        await interaction.followup.send("All done!")


async def setup(bot: commands.Bot):
    await bot.add_cog(TestCommand(bot))
