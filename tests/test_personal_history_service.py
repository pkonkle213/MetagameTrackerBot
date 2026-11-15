import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from services import personal_history_presentation_service as presentation
from services import personal_history_service as service


class PersonalHistoryServiceTests(unittest.TestCase):
    def test_history_service_keeps_the_legacy_formatter_export(self):
        self.assertIs(
            service._BuildPersonalHistoryOutput,
            presentation._BuildPersonalHistoryOutput,
        )

    def test_hub_history_adds_store_column_and_uses_hub_name(self):
        objects = SimpleNamespace(
            hub=SimpleNamespace(hub_name="North Hub"),
            store=None,
        )
        headers = ["Date", "Game", "Archetype"]
        data = [("2026-01-01", "Game", "Control")]

        with patch(
            "services.personal_history_presentation_service.BuildTableOutput",
            return_value=["table"],
        ) as build_table:
            result = presentation._BuildPersonalHistoryOutput(objects, headers, data)

        self.assertEqual(result, ["table"])
        build_table.assert_called_once_with(
            "Personal History for North Hub",
            ["Date", "Game", "Store Name", "Archetype"],
            data,
        )

    def test_empty_store_history_returns_the_existing_empty_state(self):
        objects = SimpleNamespace(
            hub=None,
            store=SimpleNamespace(store_name="Local Store"),
        )

        result = presentation._BuildPersonalHistoryOutput(objects, ["Date"], [])

        self.assertEqual(result, ["No history found."])


class PersonalHistoryQueryTests(unittest.IsolatedAsyncioTestCase):
    async def test_standings_history_routes_to_store_query(self):
        store = SimpleNamespace(store_name="Local Store")
        game = SimpleNamespace(id=1)
        format = SimpleNamespace(id=2)
        objects = SimpleNamespace(
            store=store, hub=None, region=None, game=game, format=format
        )
        start = date(2026, 1, 1)
        end = date(2026, 1, 7)
        rows = [("01/01", "Control", 3, 1, 0)]

        with (
            patch.object(service, "BuildDateRange", return_value=(start, end)),
            patch.object(
                service,
                "GetStoreStandingsHistory",
                new=AsyncMock(return_value=rows),
            ) as get_store,
            patch.object(
                service, "GetHubStandingsHistory", new=AsyncMock()
            ) as get_hub,
            patch.object(
                presentation, "BuildTableOutput", return_value=["table"]
            ) as build_table,
        ):
            result = await service.GetPersonalStandingsHistory(
                88, "", "", objects
            )

        get_store.assert_awaited_once_with(88, store, game, format, start, end)
        get_hub.assert_not_awaited()
        build_table.assert_called_once_with(
            "Personal History for Local Store",
            ["Date", "Archetype", "Wins", "Losses", "Draws"],
            rows,
        )
        self.assertEqual(result, ["table"])

    async def test_pairings_history_routes_to_hub_query_with_optional_columns(self):
        hub = SimpleNamespace(hub_name="North Hub")
        objects = SimpleNamespace(
            store=None, hub=hub, region=None, game=None, format=None
        )
        start = date(2026, 1, 1)
        end = date(2026, 1, 7)
        rows = [("01/01", "Weekly", "Control", "Midrange", "Win")]

        with (
            patch.object(service, "BuildDateRange", return_value=(start, end)),
            patch.object(
                service, "GetStorePairingsHistory", new=AsyncMock()
            ) as get_store,
            patch.object(
                service,
                "GetHubPairingsHistory",
                new=AsyncMock(return_value=rows),
            ) as get_hub,
            patch.object(
                presentation, "BuildTableOutput", return_value=["table"]
            ) as build_table,
        ):
            result = await service.GetPersonalPairingsHistory(
                88, "", "", objects
            )

        get_hub.assert_awaited_once_with(
            88, hub, None, None, None, start, end
        )
        get_store.assert_not_awaited()
        build_table.assert_called_once_with(
            "Personal History for North Hub",
            [
                "Date",
                "Region",
                "Store Name",
                "Game",
                "Format",
                "Round",
                "Your Archetype",
                "Opponent's Archetype",
                "Result",
            ],
            rows,
        )
        self.assertEqual(result, ["table"])


if __name__ == "__main__":
    unittest.main()
