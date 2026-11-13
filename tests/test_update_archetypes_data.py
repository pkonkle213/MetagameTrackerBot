import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from data.update_archetypes_data import AddUpdatedArchetypes


class FakeCursor:
    def __init__(self, one):
        self.one = one
        self.command = None
        self.parameters = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def execute(self, command, parameters):
        self.command = command
        self.parameters = parameters

    async def fetchone(self):
        return self.one


class FakeConnection:
    def __init__(self, one):
        self.fake_cursor = FakeCursor(one)
        self.commit_count = 0

    def cursor(self, **kwargs):
        return self.fake_cursor

    async def commit(self):
        self.commit_count += 1

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class UpdateArchetypesRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_inserted_rows_keep_scope_parameters_and_commit(self):
        connection = FakeConnection(3)
        store = SimpleNamespace(discord_id=123)
        game = SimpleNamespace(id=4)
        format = SimpleNamespace(id=5)

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await AddUpdatedArchetypes(
                store,
                game,
                format,
                "Old Archetype",
                "New Archetype",
                True,
                "Player",
                99,
                456,
                "Discord Player",
            )

        connect.assert_awaited_once()
        self.assertEqual(result, 3)
        self.assertEqual(
            connection.fake_cursor.parameters,
            [
                "New Archetype",
                99,
                "Player",
                456,
                "Discord Player",
                "Old Archetype",
                123,
                5,
                4,
            ],
        )
        self.assertEqual(connection.commit_count, 1)
        self.assertIn("archetype_submissions", connection.fake_cursor.command)

    async def test_zero_updated_rows_raise_a_known_error(self):
        connection = FakeConnection(0)

        with (
            patch(
                "infrastructure.database.AsyncConnection.connect",
                new=AsyncMock(return_value=connection),
            ),
            self.assertRaisesRegex(KnownError, "Unable to update archetypes"),
        ):
            await AddUpdatedArchetypes(
                SimpleNamespace(discord_id=123),
                SimpleNamespace(id=4),
                SimpleNamespace(id=5),
                "Old Archetype",
                "New Archetype",
                True,
                "Player",
                99,
                456,
                "Discord Player",
            )


if __name__ == "__main__":
    unittest.main()
