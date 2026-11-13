import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.melee_api_data import Details, GetStoreMeleeInfo


class FakeCursor:
    def __init__(self, one):
        self.one = one
        self.command = None
        self.parameters = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def execute(self, command, parameters=None):
        self.command = command
        self.parameters = parameters

    async def fetchone(self):
        return self.one


class FakeConnection:
    def __init__(self, one):
        self.fake_cursor = FakeCursor(one)

    def cursor(self, **kwargs):
        return self.fake_cursor

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class MeleeRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_store_credentials_are_scoped_to_store(self):
        details = Details("client", "secret")
        connection = FakeConnection(details)

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await GetStoreMeleeInfo(SimpleNamespace(discord_id=123))

        connect.assert_awaited_once()
        self.assertEqual(result, details)
        self.assertEqual(connection.fake_cursor.parameters, [123])
        self.assertIn("WHERE", connection.fake_cursor.command)

    async def test_unconfigured_store_returns_none(self):
        connection = FakeConnection(None)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ):
            result = await GetStoreMeleeInfo(SimpleNamespace(discord_id=123))

        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
