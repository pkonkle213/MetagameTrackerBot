from tuple_conversions import League, MTBRoles
from services.command_error_service import KnownError, Error

from discord.ext import commands
from discord import app_commands, Interaction
from services.league_services import CreateLeague, EditLeague, ViewLeague, SelectLeague
from services.league_reporting_service import (
    LeagueMetagame,
    FindPlayerStanding,
    LeagueLeaderboard,
    FullLeagueLeaderboard,
    HubLeagueLeaderboard,
    HubFullLeagueLeaderboard,
)
from services.league_race_service import LeagueTimeLapse
from output_builder import BuildTableOutput
from checks import IsStore, HasRequiredRoles


class LeagueCommands(commands.GroupCog, name="league"):
    """A group of commands for managing Leagues"""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="create", description="Create a new league")
    @app_commands.guild_only()
    @HasRequiredRoles([MTBRoles.MTStore.name])
    async def CreateTheLeague(self, interaction: Interaction):
        objects = interaction.extras.get("db_object")
        await CreateLeague(self.bot, interaction, objects)

    @app_commands.command(name="edit", description="Edit a league")
    @app_commands.guild_only()
    @HasRequiredRoles([MTBRoles.MTStore.name])
    async def EditTheLeague(self, interaction: Interaction):
        objects = interaction.extras.get("db_object")
        await EditLeague(self.bot, interaction, objects)

    @app_commands.command(
        name="information", description="Display information about a league"
    )
    @app_commands.guild_only()
    async def ViewTheLeague(self, interaction: Interaction):
        objects = interaction.extras.get("db_object")
        output = await ViewLeague(self.bot, interaction, objects)
        await interaction.followup.send(output)

    @app_commands.command(
        name="leaderboard", description="Display the top players in a league"
    )
    @app_commands.guild_only()
    @app_commands.checks.cooldown(1, 60.0, key=lambda i: (i.guild_id, i.user.id))
    async def TopPlayers(self, interaction: Interaction):
        objects = interaction.extras.get("db_object")
        league = await SelectLeague(self.bot, interaction, objects)
        if league.store_ids[0]:
            data = await HubLeagueLeaderboard(league)
        else:
            data = await LeagueLeaderboard(league)
        if len(data) > 0:
            title = f"Top Players for {league.name}"
            headers = ["Rank", "Player Name", "Points", "Win %"]
            output = BuildTableOutput(title, headers, data)
            for message in output:
                await interaction.followup.send(message)
        else:
            await interaction.followup.send("No players found", ephemeral=True)

    @app_commands.command(
        name="full_leaderboard", description="Display all players' ranks in a league"
    )
    @app_commands.guild_only()
    @HasRequiredRoles([MTBRoles.MTSubmitter.name])
    @app_commands.checks.cooldown(1, 60.0, key=lambda i: (i.guild_id, i.user.id))
    async def FullLeaderboard(self, interaction: Interaction):
        objects = interaction.extras.get("db_object")
        league = await SelectLeague(self.bot, interaction, objects)
        if league.store_ids[0]:
            data = await HubFullLeagueLeaderboard(league)
        else:
            data = await FullLeagueLeaderboard(league)
        if len(data) > 0:
            title = f"Top Players for {league.name}"
            headers = ["Rank", "Player Name", "Points", "Win %"]
            output = BuildTableOutput(title, headers, data)
            for message in output:
                await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.followup.send("No players found", ephemeral=True)

    @app_commands.command(
        name="leaderboard_race", description="Display the top players in a league"
    )
    @app_commands.guild_only()
    @IsStore()
    @app_commands.checks.cooldown(1, 60.0, key=lambda i: (i.guild_id, i.channel.id))
    async def LeaderboardRace(self, interaction: Interaction):
        objects = interaction.extras.get("db_object")
        league = await SelectLeague(self.bot, interaction, objects)
        data = await LeagueTimeLapse(league)
        await interaction.followup.send(file=data)

    @app_commands.command(
        name="metagame", description="Display the metagame of a league"
    )
    @app_commands.guild_only()
    @app_commands.checks.cooldown(1, 60.0, key=lambda i: (i.guild_id, i.user.id))
    async def LeagueMeta(self, interaction: Interaction):
        objects = interaction.extras.get("db_object")
        league = await SelectLeague(self.bot, interaction, objects)
        data = await LeagueMetagame(league)
        title = f"Metagame for {league.name}"
        headers = ["Archetype Name", "Meta %", "Win %"]
        output = BuildTableOutput(title, headers, data)
        for message in output:
            await interaction.followup.send(message)

    @app_commands.command(
        name="my_status",
        description="Shows how you compare to the top players in a league",
    )
    @app_commands.guild_only()
    @app_commands.checks.cooldown(1, 60.0, key=lambda i: (i.guild_id, i.user.id))
    async def MyStatus(self, interaction: Interaction):
        objects = interaction.extras.get("db_object")
        league = await SelectLeague(self.bot, interaction, objects)
        if not interaction.guild_id:
            raise KnownError("This command can only be used in a server")
        data = await FindPlayerStanding(
            league, interaction.user.id, interaction.guild_id
        )
        title = f"Your Status for {league.name}"
        headers = ["Points", "Win %", "Rank"]
        output = BuildTableOutput(title, headers, [data])
        for message in output:
            await interaction.followup.send(message, ephemeral=True)

    @CreateTheLeague.error
    @EditTheLeague.error
    @ViewTheLeague.error
    @TopPlayers.error
    @FullLeaderboard.error
    @LeaderboardRace.error
    @LeagueMeta.error
    @MyStatus.error
    async def Errors(
        self, interaction: Interaction, error: app_commands.AppCommandError
    ):
        await Error(self.bot, interaction, error)


async def setup(bot: commands.Bot):
    await bot.add_cog(LeagueCommands(bot))
