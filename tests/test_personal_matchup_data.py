import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.personal_matchup_data import GetPersonalMatchups
from tuple_conversions import PersonalMatchupRows


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows
        self.command = None
        self.parameters = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def execute(self, command, parameters):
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


class PersonalMatchupRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_uses_shared_connection_and_parameterized_matchup_criteria(self):
        expected = [
            PersonalMatchupRows("Control", 1, "Aggro", 2, 8, 62.5)
        ]
        connection = FakeConnection(expected)
        start_date = date(2026, 1, 1)
        end_date = date(2026, 12, 31)

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await GetPersonalMatchups(
                99,
                456,
                SimpleNamespace(id=1),
                SimpleNamespace(id=2),
                start_date,
                end_date,
            )

        connect.assert_awaited_once()
        self.assertEqual(result, expected)
        self.assertEqual(
            connection.fake_cursor.parameters,
            [99, 456, 1, 2, start_date, end_date],
        )
        self.assertIn("player_archetype_ranks", connection.fake_cursor.command)
        self.assertIn("full_metagame", connection.fake_cursor.command)
        self.assertIn("ORDER BY", connection.fake_cursor.command)


if __name__ == "__main__":
    unittest.main()
