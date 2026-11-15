import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from input_modals.league_selector import GetLeague as GetSelectedLeague
from services import league_input_modal_services as input_services
from services import (
    league_race_service,
    league_reporting_service,
    league_selection_data_service,
    league_services,
)
from services.league_presentation_service import BuildLeagueDetails
from tuple_conversions import LeaderboardRace


class LeagueServiceBoundaryTests(unittest.IsolatedAsyncioTestCase):
    def test_league_details_preserve_the_existing_display_format(self):
        league = SimpleNamespace(
            name="Store League",
            start_date=date(2026, 1, 3),
            end_date=date(2026, 2, 7),
            top_cut=8,
            description="Weekly play",
        )

        self.assertEqual(
            BuildLeagueDetails(league),
            "Store League\n"
            "  -------------------\n"
            "  Start Date: 01/03/2026\n"
            "  End Date: 02/07/2026\n"
            "  Cuts to Top: 8\n"
            "  Description: Weekly play",
        )

    def test_leaderboard_race_frame_pivots_and_accumulates_points(self):
        rows = [
            LeaderboardRace(date(2026, 1, 1), "Player A", 2),
            LeaderboardRace(date(2026, 1, 1), "Player B", 1),
            LeaderboardRace(date(2026, 1, 2), "Player A", 1),
        ]

        result = league_race_service._build_leaderboard_race_frame(rows)

        self.assertEqual(
            result.loc["2026-01-02", "Player A"],
            3,
        )
        self.assertEqual(
            result.loc["2026-01-02", "Player B"],
            1,
        )

    async def test_league_time_lapse_renders_and_returns_video_file(self):
        league = object()
        rows = [
            LeaderboardRace(date(2026, 1, 1), "Player A", 2),
            LeaderboardRace(date(2026, 1, 2), "Player A", 1),
        ]
        video_file = object()

        with (
            patch.object(
                league_race_service,
                "GetLeaderboardTimeLapse",
                new=AsyncMock(return_value=rows),
            ),
            patch.object(league_race_service, "create_league_chart_race") as render,
            patch.object(league_race_service, "File", return_value=video_file) as make_file,
        ):
            result = await league_race_service.LeagueTimeLapse(league)

        self.assertIs(result, video_file)
        self.assertEqual(render.call_args.args[1], "racing_bar_chart.mp4")
        self.assertEqual(render.call_args.args[0].loc["2026-01-02", "Player A"], 3)
        make_file.assert_called_once_with(
            "racing_bar_chart.mp4", filename="racing_bars.mp4"
        )

    async def test_league_time_lapse_rejects_empty_leaderboard(self):
        with (
            patch.object(
                league_race_service,
                "GetLeaderboardTimeLapse",
                new=AsyncMock(return_value=[]),
            ),
            self.assertRaisesRegex(KnownError, "No data found for this league"),
        ):
            await league_race_service.LeagueTimeLapse(object())

    async def test_league_leaderboard_applies_top_cut(self):
        league = SimpleNamespace(store_ids=[0], top_cut=1)
        players = [object(), object()]
        with patch.object(
            league_reporting_service,
            "GetFullLeagueLeaderboard",
            new=AsyncMock(return_value=players),
        ) as get_leaderboard:
            result = await league_reporting_service.LeagueLeaderboard(league)

        self.assertEqual(result, players[:1])
        get_leaderboard.assert_awaited_once_with(league)

    async def test_league_metagame_uses_hub_data_for_hub_league(self):
        league = SimpleNamespace(store_ids=[1])
        metagame = [object()]
        with (
            patch.object(
                league_reporting_service,
                "GetHubLeagueMetagame",
                new=AsyncMock(return_value=metagame),
            ) as get_hub_metagame,
            patch.object(
                league_reporting_service,
                "GetStoreLeagueMetagame",
                new=AsyncMock(),
            ) as get_store_metagame,
        ):
            result = await league_reporting_service.LeagueMetagame(league)

        self.assertEqual(result, metagame)
        get_hub_metagame.assert_awaited_once_with(league)
        get_store_metagame.assert_not_awaited()

    def test_validate_rejects_non_numeric_top_cut(self):
        with self.assertRaisesRegex(KnownError, "Error creating league"):
            input_services.ValidateLeagueInput(
                "01/01/2026", "12/31/2026", "eight"
            )

    async def test_create_reports_missing_insert_result(self):
        with (
            patch.object(
                input_services,
                "ValidateLeagueInput",
                return_value=(date(2026, 1, 1), date(2026, 12, 31), 8),
            ),
            patch.object(
                input_services, "InsertLeague", new=AsyncMock(return_value=None)
            ),
        ):
            with self.assertRaisesRegex(KnownError, "Unable to create league"):
                await input_services.CreateLeagueInput(
                    1,
                    SimpleNamespace(id=2),
                    SimpleNamespace(id=3),
                    "League",
                    "01/01/2026",
                    "12/31/2026",
                    "8",
                    "",
                    4,
                )

    async def test_create_reports_missing_created_league(self):
        with (
            patch.object(
                input_services,
                "ValidateLeagueInput",
                return_value=(date(2026, 1, 1), date(2026, 12, 31), 8),
            ),
            patch.object(input_services, "InsertLeague", new=AsyncMock(return_value=5)),
            patch.object(input_services, "GetLeague", new=AsyncMock(return_value=None)),
        ):
            with self.assertRaisesRegex(KnownError, "No league found"):
                await input_services.CreateLeagueInput(
                    1,
                    SimpleNamespace(id=2),
                    SimpleNamespace(id=3),
                    "League",
                    "01/01/2026",
                    "12/31/2026",
                    "8",
                    "",
                    4,
                )

    async def test_update_reports_missing_updated_league(self):
        with (
            patch.object(
                input_services,
                "ValidateLeagueInput",
                return_value=(date(2026, 1, 1), date(2026, 12, 31), 8),
            ),
            patch.object(
                input_services, "UpdateLeague", new=AsyncMock(return_value=None)
            ),
        ):
            with self.assertRaisesRegex(KnownError, "Unable to update league"):
                await input_services.UpdateLeagueInput(
                    5, "League", "01/01/2026", "12/31/2026", "8", "", 4
                )

    async def test_select_reports_empty_league_list(self):
        objects = SimpleNamespace(
            hub=SimpleNamespace(discord_id=1),
            store=None,
            game=SimpleNamespace(id=2),
            format=SimpleNamespace(id=3),
        )
        with (
            patch.object(
                league_selection_data_service,
                "GetLeagues",
                new=AsyncMock(return_value=[]),
            ),
            self.assertRaisesRegex(KnownError, "No leagues found"),
        ):
            await league_services.SelectLeague(None, None, objects)

    async def test_select_reports_modal_timeout(self):
        objects = SimpleNamespace(
            hub=SimpleNamespace(discord_id=1),
            store=None,
            game=SimpleNamespace(id=2),
            format=SimpleNamespace(id=3),
        )
        interaction = SimpleNamespace(
            response=SimpleNamespace(send_modal=AsyncMock())
        )
        modal = SimpleNamespace(
            wait=AsyncMock(return_value=True),
            is_submitted=False,
            league=None,
        )

        with (
            patch.object(
                league_selection_data_service,
                "GetLeagues",
                new=AsyncMock(return_value=[object()]),
            ),
            patch.object(league_services, "LeagueSelector", return_value=modal),
            self.assertRaisesRegex(KnownError, "League selection was not completed"),
        ):
            await league_services.SelectLeague(None, interaction, objects)

        interaction.response.send_modal.assert_awaited_once_with(modal)

    def test_selector_rejects_unknown_league_id_with_known_error(self):
        with self.assertRaisesRegex(KnownError, "No league found"):
            GetSelectedLeague(2, [SimpleNamespace(id=1)])

    async def test_missing_player_standing_becomes_service_error(self):
        with (
            patch.object(
                league_reporting_service,
                "GetHubPlayerStanding",
                new=AsyncMock(return_value=None),
            ),
            self.assertRaisesRegex(KnownError, "Unable to find player standing"),
        ):
            await league_reporting_service.FindPlayerStanding(
                SimpleNamespace(store_ids=[1]), 10, 20
            )

    def test_legacy_league_service_exports_remain_compatible(self):
        self.assertIs(
            league_services.LeagueLeaderboard,
            league_reporting_service.LeagueLeaderboard,
        )
        self.assertIs(
            league_services.LeagueTimeLapse,
            league_race_service.LeagueTimeLapse,
        )


if __name__ == "__main__":
    unittest.main()
