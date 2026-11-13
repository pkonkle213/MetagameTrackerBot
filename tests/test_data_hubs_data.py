import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.data_hubs_data import GetAllHubs, GetPossibleHubs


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


class HubDataRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def run_query(self, query, *args):
        rows = [SimpleNamespace(discord_id=1)]
        connection = FakeConnection(rows)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await query(*args)

        connect.assert_awaited_once()
        self.assertEqual(result, rows)
        return connection.fake_cursor

    async def test_possible_hubs_use_store_format_and_region_scope(self):
        cursor = await self.run_query(
            GetPossibleHubs,
            SimpleNamespace(discord_id=10, region_id=20),
            SimpleNamespace(id=30),
        )

        self.assertEqual(cursor.parameters, [10, 30, 20])
        self.assertNotIn("game_id", cursor.command)
        self.assertIn("fcm.format_id = c.format_id", cursor.command)

    async def test_all_hubs_are_selected_for_the_event(self):
        cursor = await self.run_query(
            GetAllHubs,
            SimpleNamespace(id=42),
        )

        self.assertEqual(cursor.parameters, [42])
        self.assertIn("id = %s", cursor.command)


if __name__ == "__main__":
    unittest.main()
