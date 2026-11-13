from input_modals.hub_league_input_modal import HubLeagueInputModal
import pandas as pd
from data.metagame_data import GetHubLeagueMetagame, GetStoreLeagueMetagame
from input_modals.league_selector import LeagueSelector
from tuple_conversions import (
    League,
    MetagameResult,
    TopPlayers,
    PlayerStanding,
    LeaderboardRace,
    InteractionObjects,
)
from data.league_data import (
    GetLeagues,
    GetHubFullLeagueLeaderboard,
    GetFullLeagueLeaderboard,
    GetStorePlayerStanding,
    GetHubPlayerStanding,
    GetLeaderboardTimeLapse,
)
from custom_errors import KnownError
from discord.ext import commands
from discord import Interaction, File
from input_modals.league_input_modal import LeagueInputModal
from services.league_chart_race import create_league_chart_race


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


async def FindPlayerStanding(
    league: League, user_id: int, discord_id: int
) -> PlayerStanding:
    """Displays the player's standing in a league"""
    if league.store_ids[0]:
        standing = await GetHubPlayerStanding(league, user_id)
    else:
        standing = await GetStorePlayerStanding(league, user_id)
    if standing is None:
        raise KnownError("Unable to find player standing")
    return standing


async def LeagueLeaderboard(league: League) -> list[TopPlayers]:
    """Displays the leaderboard of a league"""
    top_players = await GetFullLeagueLeaderboard(league)
    return top_players[: league.top_cut]


async def FullLeagueLeaderboard(league: League) -> list[TopPlayers]:
    """Displays the leaderboard of a league"""
    return await GetFullLeagueLeaderboard(league)


async def HubLeagueLeaderboard(league: League) -> list[TopPlayers]:
    """Displays the leaderboard of a league"""
    top_players = await GetHubFullLeagueLeaderboard(league)
    return top_players[: league.top_cut]


async def HubFullLeagueLeaderboard(league: League) -> list[TopPlayers]:
    """Displays the leaderboard of a league"""
    return await GetHubFullLeagueLeaderboard(league)


def _build_leaderboard_race_frame(
    rows: list[LeaderboardRace],
) -> pd.DataFrame:
    frame = pd.DataFrame(rows, columns=["Date", "Player", "Points"])
    frame = frame.groupby(["Date", "Player"])["Points"].sum().unstack()
    frame = frame.fillna(0)
    frame.index = pd.to_datetime(frame.index)
    return frame.cumsum()


async def LeagueTimeLapse(league: League) -> File:
    """Gets data for a racing leaderboard of a league"""
    rows = await GetLeaderboardTimeLapse(league)

    if len(rows) == 0:
        raise KnownError("No data found for this league")

    pivot_df = _build_leaderboard_race_frame(rows)
    output_filename = "racing_bar_chart.mp4"
    create_league_chart_race(
        pivot_df,
        output_filename,
        n_bars=8,
        title="League Points Leaders",
        figsize=(6, 4),
        period_length=1500,
    )

    file = File(output_filename, filename="racing_bars.mp4")
    return file


async def LeagueMetagame(league: League) -> list[MetagameResult]:
    """Displays the metagame of a league"""
    data: list[MetagameResult] = []
    if league.store_ids[0]:
        data = await GetHubLeagueMetagame(league)
    else:
        data = await GetStoreLeagueMetagame(league)
    return data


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
