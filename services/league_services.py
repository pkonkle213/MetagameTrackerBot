from input_modals.league_selector import LeagueSelector
from tuple_conversions import League, InteractionObjects
from custom_errors import KnownError
from discord.ext import commands
from discord import Interaction
from input_modals.league_input_modal import LeagueInputModal
from input_modals.hub_league_input_modal import HubLeagueInputModal
from services.league_race_service import LeagueTimeLapse
from services.league_reporting_service import (
    FindPlayerStanding,
    FullLeagueLeaderboard,
    HubFullLeagueLeaderboard,
    HubLeagueLeaderboard,
    LeagueLeaderboard,
    LeagueMetagame,
)
from services.league_presentation_service import BuildLeagueDetails
from services.league_selection_data_service import GetLeaguesForContext


async def SelectLeague(
    bot: commands.Bot,
    interaction: Interaction,
    objects: InteractionObjects | None,
    isEdit: bool = False,
) -> League:
    """Select a league through Discord after loading the context's choices."""
    leagues = await GetLeaguesForContext(objects)
    modal = LeagueSelector(
        bot,
        objects.store,
        objects.hub,
        objects.game,
        objects.format,
        leagues,
        isEdit=isEdit,
    )

    await interaction.response.send_modal(modal)
    await modal.wait()

    if not modal.is_submitted or modal.league is None:
        raise KnownError("League selection was not completed.")

    return modal.league


async def ViewLeague(
    bot: commands.Bot, interaction: Interaction, objects: InteractionObjects | None
) -> str:
    """View a league"""
    league = await SelectLeague(bot, interaction, objects)
    return BuildLeagueDetails(league)


async def EditLeague(
    bot: commands.Bot, interaction: Interaction, objects: InteractionObjects | None
):
    """Edit a league"""
    await SelectLeague(bot, interaction, objects, isEdit=True)


async def CreateLeague(
    bot: commands.Bot, interaction: Interaction, objects: InteractionObjects | None
):
    """Create a league"""
    if (
        not objects
        or (not objects.store and not objects.hub)
        or not objects.game
        or not objects.format
    ):
        raise KnownError("Insufficient mapping to complete this command")

    if objects.hub:
        modal = await HubLeagueInputModal.create(
            bot, objects.hub, objects.game, objects.format
        )
    else:
        modal = LeagueInputModal(bot, objects.store, objects.game, objects.format)
    await interaction.response.send_modal(modal)
    await modal.wait()
