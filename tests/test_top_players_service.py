import unittest
from datetime import date
from unittest.mock import AsyncMock, patch

from services.top_players_services import GetTopPlayers
from tuple_conversions import InteractionObjects, OutputToBuild, TopPlayers


class TopPlayersServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_returns_leaderboard_table_for_selected_context_and_dates(self):
        store = object()
        game = object()
        format = object()
        objects = InteractionObjects(store, None, None, game, format)
        start_date = date(2026, 1, 1)
        end_date = date(2026, 12, 31)
        rows = [TopPlayers(1, "Player One", 9, 75.0)]

        with (
            patch(
                "services.top_players_services.BuildDateRange",
                return_value=(start_date, end_date),
            ),
            patch(
                "services.top_players_services.GetTopPlayerData",
                new=AsyncMock(return_value=rows),
            ) as get_data,
            patch(
                "services.date_functions.GetToday",
                return_value=date(2026, 6, 1),
            ),
        ):
            result = await GetTopPlayers(objects, "", "")

        get_data.assert_awaited_once_with(store, game, format, start_date, end_date)
        self.assertEqual(
            result,
            OutputToBuild(
                "Top Players from 01/01 to 12/31",
                ["Rank", "Name", "Points", "Win %"],
                rows,
            ),
        )


if __name__ == "__main__":
    unittest.main()
