import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.personal_history_data import (
    GetHubPairingsHistory,
    GetHubStandingsHistory,
    GetStorePairingsHistory,
    GetStoreStandingsHistory,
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

    async def execute(self, command, parameters=None):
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


class PersonalHistoryRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def run_query(self, query, *args):
        rows = [("11/13/2026", "Control", 2, 1, 0)]
        connection = FakeConnection(rows)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await query(*args)

        connect.assert_awaited_once()
        self.assertEqual(result, rows)
        return connection.fake_cursor

    async def test_store_pairings_history_keeps_scope_and_player_filters(self):
        cursor = await self.run_query(
            GetStorePairingsHistory,
            99,
            SimpleNamespace(discord_id=456),
            SimpleNamespace(id=1),
            SimpleNamespace(id=2),
            date(2026, 1, 1),
            date(2026, 12, 31),
        )

        self.assertEqual(
            cursor.parameters,
            [99, 456, date(2026, 1, 1), date(2026, 12, 31), 1, 2],
        )
        self.assertIn("pn.submitter_id = %s", cursor.command)
        self.assertIn("s.discord_id = %s", cursor.command)
        self.assertIn("e.game_id = %s", cursor.command)
        self.assertIn("e.format_id = %s", cursor.command)
        self.assertIn("ORDER BY", cursor.command)

    async def test_hub_pairings_history_keeps_hub_and_region_filters(self):
        cursor = await self.run_query(
            GetHubPairingsHistory,
            99,
            SimpleNamespace(discord_id=789),
            SimpleNamespace(id=3),
            SimpleNamespace(id=1),
            SimpleNamespace(id=2),
            date(2026, 1, 1),
            date(2026, 12, 31),
        )

        self.assertEqual(
            cursor.parameters,
            [99, date(2026, 1, 1), date(2026, 12, 31), 789, 1, 2, 3],
        )
        self.assertIn("sah.hub_discord_id = %s", cursor.command)
        self.assertIn("s.region_id = %s", cursor.command)
        self.assertIn("pn.submitter_id = %s", cursor.command)

    async def test_hub_standings_history_keeps_hub_and_region_filters(self):
        cursor = await self.run_query(
            GetHubStandingsHistory,
            99,
            SimpleNamespace(discord_id=789),
            SimpleNamespace(id=3),
            SimpleNamespace(id=1),
            SimpleNamespace(id=2),
            date(2026, 1, 1),
            date(2026, 12, 31),
        )

        self.assertEqual(
            cursor.parameters,
            [99, date(2026, 1, 1), date(2026, 12, 31), 789, 1, 2, 3],
        )
        self.assertIn("sah.hub_discord_id = %s", cursor.command)
        self.assertIn("sv.region_id = %s", cursor.command)
        self.assertIn("pn.submitter_id = %s", cursor.command)

    async def test_store_standings_history_keeps_store_and_player_filters(self):
        cursor = await self.run_query(
            GetStoreStandingsHistory,
            99,
            SimpleNamespace(discord_id=456),
            SimpleNamespace(id=1),
            SimpleNamespace(id=2),
            date(2026, 1, 1),
            date(2026, 12, 31),
        )

        self.assertEqual(
            cursor.parameters,
            [99, date(2026, 1, 1), date(2026, 12, 31), 456, 1, 2],
        )
        self.assertIn("s.discord_id = %s", cursor.command)
        self.assertIn("e.game_id = %s", cursor.command)
        self.assertIn("e.format_id = %s", cursor.command)
        self.assertIn("pn.submitter_id = %s", cursor.command)


if __name__ == "__main__":
    unittest.main()
