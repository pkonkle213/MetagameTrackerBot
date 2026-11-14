import pandas as pd
from discord import File

from custom_errors import KnownError
from data.league_data import GetLeaderboardTimeLapse
from services.league_chart_race import create_league_chart_race
from tuple_conversions import LeaderboardRace, League


def _build_leaderboard_race_frame(
    rows: list[LeaderboardRace],
) -> pd.DataFrame:
    frame = pd.DataFrame(rows, columns=["Date", "Player", "Points"])
    frame = frame.groupby(["Date", "Player"])["Points"].sum().unstack()
    frame = frame.fillna(0)
    frame.index = pd.to_datetime(frame.index)
    return frame.cumsum()


async def LeagueTimeLapse(league: League) -> File:
    """Render a league's cumulative leaderboard as a race video."""
    rows = await GetLeaderboardTimeLapse(league)

    if not rows:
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
    return File(output_filename, filename="racing_bars.mp4")
