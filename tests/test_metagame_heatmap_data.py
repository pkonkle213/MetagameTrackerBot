import unittest
from datetime import date
from unittest.mock import AsyncMock, patch

from data.metagame_heatmap_data import (
    GetMetagameHeatmap,
    MetagameHeatmapRow,
)


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows
        self.command = None
        self.parameters = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def execute(self, command, parameters):
        self.command = command
        self.parameters = parameters

    async def fetchall(self):
        return self.rows


class FakeConnection:
    def __init__(self, rows):
        self.fake_cursor = FakeCursor(rows)

    def cursor(self, **kwargs):
        return self.fake_cursor

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class MetagameHeatmapRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def run_scope_query(self, scope, scope_id=None):
        rows = [MetagameHeatmapRow("Control", 4, 60.0, "Aggro", 12, 55.0)]
        connection = FakeConnection(rows)
        start_date = date(2026, 1, 1)
        end_date = date(2026, 12, 31)

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await GetMetagameHeatmap(
                1,
                2,
                start_date,
                end_date,
                scope,
                scope_id,
            )

        connect.assert_awaited_once()
        self.assertEqual(result, rows)
        return connection.fake_cursor

    async def test_data_scope_keeps_date_and_game_filters_and_player_ranking(self):
        cursor = await self.run_scope_query("data")

        self.assertEqual(cursor.parameters, [1, 2, date(2026, 1, 1), date(2026, 12, 31)])
        self.assertIn("s.used_for_data = TRUE", cursor.command)
        self.assertIn("ORDER BY ac.player_count DESC", cursor.command)
        self.assertIn("overall_win_percent", cursor.command)
        self.assertIn("games_against", cursor.command)

    async def test_store_scope_is_parameterized(self):
        cursor = await self.run_scope_query("store", scope_id=456)

        self.assertEqual(
            cursor.parameters,
            [1, 2, date(2026, 1, 1), date(2026, 12, 31), 456],
        )
        self.assertIn("s.discord_id = %s", cursor.command)

    async def test_hub_scope_is_parameterized_and_region_aware(self):
        cursor = await self.run_scope_query("hub", scope_id=789)

        self.assertEqual(cursor.parameters[-1], 789)
        self.assertIn("FROM hubs_view hv", cursor.command)
        self.assertIn("region_channel_maps", cursor.command)

    async def test_unknown_scope_is_rejected_before_opening_database(self):
        with (
            patch(
                "infrastructure.database.AsyncConnection.connect",
                new=AsyncMock(),
            ) as connect,
            self.assertRaisesRegex(ValueError, "Unsupported metagame heatmap scope"),
        ):
            await GetMetagameHeatmap(
                1,
                2,
                date(2026, 1, 1),
                date(2026, 12, 31),
                "unknown",
            )

        connect.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
