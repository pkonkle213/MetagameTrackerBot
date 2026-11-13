import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.download_data import (
    GetPlayerPairingData,
    GetPlayerStandingData,
    GetStorePairingData,
    GetStoreStandingData,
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


class DownloadRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def run_query(self, query, *args, rows):
        connection = FakeConnection(rows)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await query(*args)

        connect.assert_awaited_once()
        self.assertEqual(result, rows)
        return connection.fake_cursor

    async def test_store_standings_query_keeps_store_context_and_dates(self):
        cursor = await self.run_query(
            GetStoreStandingData,
            SimpleNamespace(discord_id=123),
            SimpleNamespace(id=4),
            SimpleNamespace(id=5),
            date(2026, 1, 1),
            date(2026, 12, 31),
            rows=[object()],
        )

        self.assertEqual(
            cursor.parameters,
            [123, 4, 5, date(2026, 1, 1), date(2026, 12, 31)],
        )
        self.assertIn("e.discord_id = %s", cursor.command)
        self.assertIn("e.game_id = %s", cursor.command)
        self.assertIn("e.format_id = %s", cursor.command)

    async def test_store_pairings_query_keeps_store_context_and_dates(self):
        cursor = await self.run_query(
            GetStorePairingData,
            SimpleNamespace(discord_id=123),
            SimpleNamespace(id=4),
            SimpleNamespace(id=5),
            date(2026, 1, 1),
            date(2026, 12, 31),
            rows=[object()],
        )

        self.assertEqual(
            cursor.parameters,
            [123, 4, 5, date(2026, 1, 1), date(2026, 12, 31)],
        )
        self.assertIn("s.discord_id = %s", cursor.command)
        self.assertIn("e.game_id = %s", cursor.command)
        self.assertIn("e.format_id = %s", cursor.command)

    async def test_player_pairings_query_keeps_submitter_filter(self):
        cursor = await self.run_query(
            GetPlayerPairingData,
            SimpleNamespace(discord_id=123),
            SimpleNamespace(id=4),
            SimpleNamespace(id=5),
            date(2026, 1, 1),
            date(2026, 12, 31),
            99,
            rows=[object()],
        )

        self.assertEqual(
            cursor.parameters,
            [123, 99, 4, 5, date(2026, 1, 1), date(2026, 12, 31)],
        )
        self.assertIn("pn.submitter_id = %s", cursor.command)
        self.assertIn("s.discord_id = %s", cursor.command)

    async def test_player_standings_query_keeps_submitter_filter(self):
        cursor = await self.run_query(
            GetPlayerStandingData,
            SimpleNamespace(discord_id=123),
            SimpleNamespace(id=4),
            SimpleNamespace(id=5),
            date(2026, 1, 1),
            date(2026, 12, 31),
            99,
            rows=[object()],
        )

        self.assertEqual(
            cursor.parameters,
            [123, 4, 5, date(2026, 1, 1), date(2026, 12, 31), 99],
        )
        self.assertIn("pn.submitter_id = %s", cursor.command)
        self.assertIn("e.discord_id = %s", cursor.command)

    async def test_store_standings_supports_optional_game_and_format(self):
        cursor = await self.run_query(
            GetStoreStandingData,
            SimpleNamespace(discord_id=123),
            None,
            None,
            date(2026, 1, 1),
            date(2026, 12, 31),
            rows=[],
        )

        self.assertEqual(
            cursor.parameters,
            [123, date(2026, 1, 1), date(2026, 12, 31)],
        )


if __name__ == "__main__":
    unittest.main()
