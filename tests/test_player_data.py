import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.player_data import GetStats, GetTopPlayerData
from tuple_conversions import TopPlayers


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


class PlayerRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def run_query(self, query, *args):
        rows = [TopPlayers(1, "Player One", 9, 75.0)]
        connection = FakeConnection(rows)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ):
            result = await query(*args)
        return result, connection.fake_cursor

    async def test_leaderboard_query_applies_store_game_format_and_date_range(self):
        store = SimpleNamespace(discord_id=456)
        game = SimpleNamespace(id=1)
        format = SimpleNamespace(id=2)
        start_date = date(2026, 1, 1)
        end_date = date(2026, 12, 31)

        result, cursor = await self.run_query(
            GetTopPlayerData,
            store,
            game,
            format,
            start_date,
            end_date,
        )

        self.assertEqual(result, [TopPlayers(1, "Player One", 9, 75.0)])
        self.assertEqual(
            cursor.parameters,
            [start_date, end_date, 2, 1, 456],
        )
        self.assertIn("e.format_id = %s", cursor.command)
        self.assertIn("e.game_id = %s", cursor.command)
        self.assertIn("s.discord_id = %s", cursor.command)
        self.assertIn("LIMIT", cursor.command)

    async def test_personal_stats_query_uses_shared_database_boundary(self):
        game = SimpleNamespace(id=1)
        format = SimpleNamespace(id=2)
        start_date = date(2026, 1, 1)
        end_date = date(2026, 12, 31)

        _, cursor = await self.run_query(
            GetStats,
            456,
            game,
            format,
            99,
            start_date,
            end_date,
        )

        self.assertEqual(
            cursor.parameters,
            [99, 2, 1, start_date, end_date, 456],
        )
        self.assertIn("pn.submitter_id = %s", cursor.command)
        self.assertIn("e.format_id = %s", cursor.command)
        self.assertIn("e.game_id = %s", cursor.command)
        self.assertIn("e.discord_id = %s", cursor.command)


if __name__ == "__main__":
    unittest.main()
