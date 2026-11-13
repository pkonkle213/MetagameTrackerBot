import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.automated_updates_data import GetDataChannels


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


class AutomatedUpdatesRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_data_channels_are_filtered_by_configured_guild(self):
        rows = [SimpleNamespace(game_id=1, format_id=2, channel_id=3)]
        connection = FakeConnection(rows)

        with (
            patch(
                "infrastructure.database.AsyncConnection.connect",
                new=AsyncMock(return_value=connection),
            ) as connect,
            patch("data.automated_updates_data.DATAGUILDID", 456),
        ):
            result = await GetDataChannels()

        connect.assert_awaited_once()
        self.assertEqual(result, rows)
        self.assertEqual(connection.fake_cursor.parameters, [456])
        self.assertIn("WHERE fcm.discord_id = %s", connection.fake_cursor.command)


if __name__ == "__main__":
    unittest.main()
