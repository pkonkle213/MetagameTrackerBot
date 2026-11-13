import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.elimination_rounds_data import (
    GetEliminationPairings,
    GetEliminationStandings,
)


class FakeCursor:
    def __init__(self, connection, rows):
        self.connection = connection
        self.rows = rows
        self.command = None
        self.parameters = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def execute(self, command, parameters=None):
        if not self.connection.is_open:
            raise AssertionError("query executed after connection closed")
        self.command = command
        self.parameters = parameters

    async def fetchall(self):
        return self.rows


class FakeConnection:
    def __init__(self, rows):
        self.fake_cursor = FakeCursor(self, rows)
        self.is_open = False

    def cursor(self, **kwargs):
        return self.fake_cursor

    async def __aenter__(self):
        self.is_open = True
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        self.is_open = False
        return False


class EliminationRoundsRepositoryTests(unittest.IsolatedAsyncioTestCase):
    def make_event(self):
        return SimpleNamespace(
            id=42,
            event_date=date(2026, 11, 4),
            event_name="Weekly Event",
        )

    async def test_standings_query_runs_before_connection_closes(self):
        rows = [SimpleNamespace(archetype_played="Control", wins=3, losses=1, draws=0)]
        connection = FakeConnection(rows)

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await GetEliminationStandings(self.make_event())

        connect.assert_awaited_once()
        self.assertEqual(result, rows)
        self.assertEqual(connection.fake_cursor.parameters, [42])

    async def test_pairing_query_parameterizes_both_event_filters(self):
        rows = [SimpleNamespace(round_number=4)]
        connection = FakeConnection(rows)

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await GetEliminationPairings(self.make_event())

        connect.assert_awaited_once()
        self.assertEqual(result, rows)
        self.assertEqual(connection.fake_cursor.parameters, [42, 42])
        self.assertEqual(connection.fake_cursor.command.count("%s"), 2)


if __name__ == "__main__":
    unittest.main()
