import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.invites_data import GetConnectedHubsInvites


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


class HubInvitesRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_invites_keep_guild_region_and_format_filters(self):
        rows = [SimpleNamespace(hub_name="Community Hub", invite="https://example.test")]
        connection = FakeConnection(rows)

        with (
            patch(
                "infrastructure.database.AsyncConnection.connect",
                new=AsyncMock(return_value=connection),
            ) as connect,
            patch("data.invites_data.DATAGUILDID", 99),
        ):
            result = await GetConnectedHubsInvites(
                SimpleNamespace(region_id=7),
                SimpleNamespace(id=5),
            )

        connect.assert_awaited_once()
        self.assertEqual(result, rows)
        self.assertEqual(
            connection.fake_cursor.parameters,
            [99, 7, 5, 7, 5],
        )
        self.assertEqual(connection.fake_cursor.command.count("%s"), 5)
        self.assertIn("UNION ALL", connection.fake_cursor.command)


if __name__ == "__main__":
    unittest.main()
