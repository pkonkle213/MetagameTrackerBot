from custom_errors import KnownError
from data.league_data import (
    GetFullLeagueLeaderboard,
    GetHubFullLeagueLeaderboard,
    GetHubPlayerStanding,
    GetStorePlayerStanding,
)
from data.metagame_data import GetHubLeagueMetagame, GetStoreLeagueMetagame
from tuple_conversions import League, MetagameResult, PlayerStanding, TopPlayers


async def FindPlayerStanding(
    league: League, user_id: int, discord_id: int
) -> PlayerStanding:
    """Return a player's standing in a league."""
    if league.store_ids[0]:
        standing = await GetHubPlayerStanding(league, user_id)
    else:
        standing = await GetStorePlayerStanding(league, user_id)
    if standing is None:
        raise KnownError("Unable to find player standing")
    return standing


async def LeagueLeaderboard(league: League) -> list[TopPlayers]:
    """Return the top-cut leaderboard for a store league."""
    top_players = await GetFullLeagueLeaderboard(league)
    return top_players[: league.top_cut]


async def FullLeagueLeaderboard(league: League) -> list[TopPlayers]:
    """Return the complete leaderboard for a store league."""
    return await GetFullLeagueLeaderboard(league)


async def HubLeagueLeaderboard(league: League) -> list[TopPlayers]:
    """Return the top-cut leaderboard for a hub league."""
    top_players = await GetHubFullLeagueLeaderboard(league)
    return top_players[: league.top_cut]


async def HubFullLeagueLeaderboard(league: League) -> list[TopPlayers]:
    """Return the complete leaderboard for a hub league."""
    return await GetHubFullLeagueLeaderboard(league)


async def LeagueMetagame(league: League) -> list[MetagameResult]:
    """Return metagame results for a league."""
    if league.store_ids[0]:
        return await GetHubLeagueMetagame(league)
    return await GetStoreLeagueMetagame(league)
