from input_modals.league_selector import LeagueSelector
from tuple_conversions import League, InteractionObjects
from data.league_data import GetLeagues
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


async def SelectLeague(
    bot: commands.Bot,
    interaction: Interaction,
    objects: InteractionObjects | None,
    isEdit: bool = False,
) -> League:
    """Selects a league from the database"""
    if (
        not objects
        or (not objects.hub and not objects.store)
        or not objects.game
        or not objects.format
    ):
        raise KnownError(
            "No store, game, or format found. Leagues must be created in a format mapped channel"
        )

    if objects.hub:
        discord_id = objects.hub.discord_id

    if objects.store:
        discord_id = objects.store.discord_id
    leagues = await GetLeagues(discord_id, objects.game.id, objects.format.id)
    if not leagues:
        raise KnownError("No leagues found")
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
    return f"""{league.name}
  -------------------
  Start Date: {league.start_date.strftime("%m/%d/%Y")}
  End Date: {league.end_date.strftime("%m/%d/%Y")}
  Cuts to Top: {league.top_cut}
  Description: {league.description}"""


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
