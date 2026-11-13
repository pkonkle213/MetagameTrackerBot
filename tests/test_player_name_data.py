import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.player_name_data import GetArchetypeModalDetails, GetUserName, PlayerDetails


class FakeCursor:
    def __init__(self, one=None):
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
    def __init__(self, one=None):
        self.fake_cursor = FakeCursor(one)

    def cursor(self, **kwargs):
        return self.fake_cursor

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class PlayerNameRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def run_query(self, query, *args, one=None):
        connection = FakeConnection(one)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await query(*args)
        connect.assert_awaited_once()
        return result, connection.fake_cursor

    async def test_archetype_modal_query_filters_user_game_and_format(self):
        details = PlayerDetails("Player", ["Control"])
        result, cursor = await self.run_query(
            GetArchetypeModalDetails,
            99,
            SimpleNamespace(id=1),
            SimpleNamespace(id=2),
            one=details,
        )

        self.assertEqual(result, details)
        self.assertEqual(cursor.parameters, [99, 1, 2])
        self.assertIn("LIMIT", cursor.command)

    async def test_archetype_modal_keeps_empty_fallback(self):
        result, _ = await self.run_query(
            GetArchetypeModalDetails,
            99,
            SimpleNamespace(id=1),
            SimpleNamespace(id=2),
        )

        self.assertEqual(result, PlayerDetails("", []))

    async def test_archetype_modal_preserves_saved_name_without_archetypes(self):
        details = PlayerDetails("Player", [])
        result, cursor = await self.run_query(
            GetArchetypeModalDetails,
            99,
            SimpleNamespace(id=1),
            SimpleNamespace(id=2),
            one=details,
        )

        self.assertEqual(result, details)
        self.assertIn("LEFT JOIN archetypes a", cursor.command)
        self.assertIn("ARRAY[]::TEXT[]", cursor.command)

    async def test_user_name_lookup_returns_name_and_empty_fallback(self):
        result, cursor = await self.run_query(GetUserName, 99, one=("Player",))
        self.assertEqual(result, "Player")
        self.assertEqual(cursor.parameters, [99])

        result, _ = await self.run_query(GetUserName, 99)
        self.assertEqual(result, "")


if __name__ == "__main__":
    unittest.main()
