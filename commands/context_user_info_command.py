from discord import Interaction, Member, app_commands
from discord.ext import commands

from custom_errors import KnownError
from services.command_error_service import Error
from services.user_info_services import GetUserData


class UserInfoCommand(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

        self.user_info_context_menu = app_commands.ContextMenu(
            name="Get User Info",  # This is the name of the command displayed in Discord
            callback=self.GetUserInfo,  # The function to call when the command is used
        )
        # Add the context menu to the bot's command tree
        self.bot.tree.add_command(self.user_info_context_menu)

    @app_commands.guild_only()
    async def GetUserInfo(self, interaction: Interaction, member: Member):
        """Callback for the 'Get User Info' context menu command."""
        await interaction.response.defer(ephemeral=True, thinking=False)
        try:
            objects = interaction.extras.get("db_object")
            if not objects:
                raise KnownError("Not enough information found to complete command")
            (
                player_name,
                win_percent,
                attendance_rate,
                last_played,
                top_decks,
            ) = await GetUserData(objects, member.id)

            output = f"Player Name: {player_name}\n"
            output += "For the past year...\n"
            # output += f"Win %: {win_percent}\n"
            output += f"Attendance: {attendance_rate}%\n"
            output += f"Last Played: {last_played.archetype_played} ({last_played.event_date})\n"
            output += "Most Played Decks - % played:\n"
            for deck in top_decks:
                output += f"\t{deck.archetype_played} - {deck.chance_played}%\n"
            await interaction.followup.send(output, ephemeral=True)
        except KnownError as error:
            await Error(self.bot, interaction, error)
        except Exception as exception:
            await Error(self.bot, interaction, exception)


async def setup(bot: commands.Bot):
    await bot.add_cog(UserInfoCommand(bot))
