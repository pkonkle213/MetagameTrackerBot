import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.update_player_names_data import (
    UpdatePlayerNameInArchetypes,
    UpdatePlayerNamesInPairings,
    UpdatePlayerNamesInStandings,
)


class FakeCursor:
    def __init__(self, rowcount=2):
        self.rowcount = rowcount
        self.command = None
        self.parameters = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def execute(self, command, parameters):
        self.command = command
        self.parameters = parameters


class FakeConnection:
    def __init__(self, cursor):
        self.fake_cursor = cursor

    def cursor(self, **kwargs):
        return self.fake_cursor

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class UpdatePlayerNamesRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def run_update(self, function, *args):
        cursor = FakeCursor()
        connection = FakeConnection(cursor)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await function(*args)

        connect.assert_awaited_once()
        return result, cursor

    def scope(self):
        return (
            SimpleNamespace(discord_id=10),
            SimpleNamespace(id=20),
            SimpleNamespace(id=30),
        )

    async def test_standings_update_parameterizes_names_and_event_scope(self):
        store, game, format = self.scope()
        result, cursor = await self.run_update(
            UpdatePlayerNamesInStandings,
            store,
            game,
            format,
            "Old O'Brien",
            "New O'Brien",
        )

        self.assertEqual(result, 2)
        self.assertEqual(
            cursor.parameters,
            ("New O'Brien", 10, 20, 30, "Old O'Brien"),
        )
        self.assertNotIn("Old O'Brien", cursor.command)
        self.assertNotIn("New O'Brien", cursor.command)

    async def test_pairings_update_uses_parameters_for_each_player_slot(self):
        store, game, format = self.scope()
        result, cursor = await self.run_update(
            UpdatePlayerNamesInPairings,
            store,
            game,
            format,
            "Old Name",
            "New Name",
        )

        self.assertEqual(result, 2)
        self.assertEqual(
            cursor.parameters,
            (
                "Old Name",
                "New Name",
                "Old Name",
                "New Name",
                10,
                20,
                30,
                "Old Name",
                "Old Name",
            ),
        )
        self.assertNotIn("Old Name", cursor.command)
        self.assertNotIn("New Name", cursor.command)

    async def test_archetype_update_parameterizes_names_and_event_scope(self):
        store, game, format = self.scope()
        result, cursor = await self.run_update(
            UpdatePlayerNameInArchetypes,
            store,
            game,
            format,
            "Old Name",
            "New Name",
        )

        self.assertEqual(result, 2)
        self.assertEqual(cursor.parameters, ("New Name", 10, 20, 30, "Old Name"))
        self.assertNotIn("Old Name", cursor.command)
        self.assertNotIn("New Name", cursor.command)


if __name__ == "__main__":
    unittest.main()
