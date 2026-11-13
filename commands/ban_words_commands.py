from discord import Interaction, app_commands
from discord.ext import commands

from checks import HasRequiredRoles, IsPaidStore
from custom_errors import KnownError
from output_builder import BuildTableOutput
from services.ban_word_services import AddBadWord, Offenders
from services.command_error_service import Error
from tuple_conversions import MTBRoles


class BannedWordCommands(commands.GroupCog, name="banned_words"):
    """A group of commands for managing banned words"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="add", description="Add a banned word")
    @app_commands.guild_only()
    @IsPaidStore()
    @HasRequiredRoles([MTBRoles.MTStore.name])
    async def BadWord(self, interaction: Interaction, word: str) -> None:
        """
        Parameters
        ----------
        word: string
            The inappropriate word or phrase to ban
        """
        await interaction.response.defer(ephemeral=True, thinking=True)
        if len(word) < 3:
            await interaction.followup.send("Word must be at least 3 characters long")
        else:
            objects = interaction.extras.get("db_object")
            if not objects or not objects.store:
                raise KnownError("This aint no store")
            check = await AddBadWord(objects.store, word)
            if check:
                await interaction.followup.send(
                    "Word added and offending archetypes disabled"
                )
            else:
                await interaction.followup.send(f"Unable to ban this work")

    @app_commands.command(
        name="offenders", description="See who has been flagged for bad words/phrases"
    )
    @HasRequiredRoles([MTBRoles.MTStore.name])
    @app_commands.guild_only()
    @IsPaidStore()
    @app_commands.checks.cooldown(1, 60.0, key=lambda i: (i.guild_id, i.user.id))
    async def StoreOffenders(self, interaction: Interaction):
        await interaction.response.defer(ephemeral=True, thinking=False)
        objects = interaction.extras.get("db_object")
        if not objects or not objects.store:
            raise KnownError("This command is only available to stores")
        table = await Offenders(objects.game, objects.format, objects.store)
        output = BuildTableOutput(table.title, table.headers, table.data)
        for message in output:
            await interaction.followup.send(message)

    @BadWord.error
    @StoreOffenders.error
    async def Errors(
        self, interaction: Interaction, error: app_commands.AppCommandError
    ):
        await Error(self.bot, interaction, error)


async def setup(bot: commands.Bot):
    await bot.add_cog(BannedWordCommands(bot))
