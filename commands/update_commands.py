from tuple_conversions import MTBRoles
from discord import Interaction, app_commands
from discord.ext import commands
from custom_errors import KnownError

from checks import IsStore, IsPaidStore, isMTSubmitter, HasRequiredRoles
from services.command_error_service import Error
from services.store_services import UpdateDetails
from input_modals.update_archetype_modal import UpdateArchetypeModal
from input_modals.update_playernames_modal import UpdatePlayerNamesModal


class UpdateCommands(commands.GroupCog, name="update"):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="archetypes", description="Mass updates archetypes")
    @app_commands.guild_only()
    @HasRequiredRoles([MTBRoles.MTSubmitter.name])
    @IsStore()
    async def UpdateArchetypes(self, interaction: Interaction):
        objects = interaction.extras.get("db_object")
        if not objects or not objects.store or not objects.game or not objects.format:
            raise KnownError("No store, game, or format found.")
        modal = UpdateArchetypeModal(
            self.bot, objects.store, objects.game, objects.format
        )
        await interaction.response.send_modal(modal)
        await modal.wait()

    @app_commands.command(name="player_names", description="Mass updates player names")
    @app_commands.guild_only()
    @HasRequiredRoles([MTBRoles.MTSubmitter.name])
    @IsPaidStore()
    async def UpdatePlayerNames(self, interaction: Interaction):
        objects = interaction.extras.get("db_object")
        if not objects or not objects.store or not objects.game or not objects.format:
            raise KnownError("No store, game, or format found.")

        modal = UpdatePlayerNamesModal(objects.store, objects.game, objects.format)
        await interaction.response.send_modal(modal)
        await modal.wait()

        if not modal.is_submitted:
            await interaction.followup.send(
                "No player names were updated.", ephemeral=True
            )
            return

        await interaction.followup.send("Player names updated!", ephemeral=True)

    @app_commands.command(name="profile", description="Updates the hub/store profile")
    @app_commands.guild_only()
    @app_commands.checks.cooldown(1, 60.0, key=lambda i: (i.guild_id, i.user.id))
    @HasRequiredRoles([MTBRoles.MTStore.name])
    async def UpdateProfile(self, interaction: Interaction):
        """Updates all info in the profile of the hub or store"""
        result = await UpdateDetails(self.bot, interaction)
        await result.interaction.followup.send(
            result.message,
            ephemeral=True,
            view=result.view,
        )

    @UpdateProfile.error
    @UpdateArchetypes.error
    @UpdatePlayerNames.error
    async def Errors(
        self, interaction: Interaction, error: app_commands.AppCommandError
    ):
        await Error(self.bot, interaction, error)


async def setup(bot: commands.Bot):
    await bot.add_cog(UpdateCommands(bot))
