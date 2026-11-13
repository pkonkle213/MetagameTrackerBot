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

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def execute(self, command, parameters=None):
        self.command = command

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
        return connection.fake_cursor.command

    async def test_store_pairings_history_keeps_scope_and_player_filters(self):
        query = await self.run_query(
            GetStorePairingsHistory,
            99,
            SimpleNamespace(discord_id=456),
            SimpleNamespace(id=1),
            SimpleNamespace(id=2),
            date(2026, 1, 1),
            date(2026, 12, 31),
        )

        self.assertIn("pn.submitter_id = 99", query)
        self.assertIn("s.discord_id = 456", query)
        self.assertIn("e.game_id = 1", query)
        self.assertIn("e.format_id = 2", query)
        self.assertIn("ORDER BY", query)

    async def test_hub_pairings_history_keeps_hub_and_region_filters(self):
        query = await self.run_query(
            GetHubPairingsHistory,
            99,
            SimpleNamespace(discord_id=789),
            SimpleNamespace(id=3),
            SimpleNamespace(id=1),
            SimpleNamespace(id=2),
            date(2026, 1, 1),
            date(2026, 12, 31),
        )

        self.assertIn("sah.hub_discord_id = 789", query)
        self.assertIn("s.region_id = 3", query)
        self.assertIn("pn.submitter_id = 99", query)

    async def test_hub_standings_history_keeps_hub_and_region_filters(self):
        query = await self.run_query(
            GetHubStandingsHistory,
            99,
            SimpleNamespace(discord_id=789),
            SimpleNamespace(id=3),
            SimpleNamespace(id=1),
            SimpleNamespace(id=2),
            date(2026, 1, 1),
            date(2026, 12, 31),
        )

        self.assertIn("sah.hub_discord_id = 789", query)
        self.assertIn("sv.region_id = 3", query)
        self.assertIn("pn.submitter_id = 99", query)

    async def test_store_standings_history_keeps_store_and_player_filters(self):
        query = await self.run_query(
            GetStoreStandingsHistory,
            99,
            SimpleNamespace(discord_id=456),
            SimpleNamespace(id=1),
            SimpleNamespace(id=2),
            date(2026, 1, 1),
            date(2026, 12, 31),
        )

        self.assertIn("s.discord_id = 456", query)
        self.assertIn("e.game_id = 1", query)
        self.assertIn("e.format_id = 2", query)
        self.assertIn("pn.submitter_id = 99", query)


if __name__ == "__main__":
    unittest.main()
