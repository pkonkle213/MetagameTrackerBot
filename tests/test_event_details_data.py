import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.event_data import EventResult, GetEventDetails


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


class EventDetailsRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_returns_results_filtered_and_ordered_for_event(self):
        expected = [EventResult("Control", 3, 1, 0)]
        connection = FakeConnection(expected)

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ):
            result = await GetEventDetails(81)

        self.assertEqual(result, expected)
        self.assertEqual(connection.fake_cursor.parameters, [81])
        self.assertIn("fp.event_id = %s", connection.fake_cursor.command)
        self.assertIn("COALESCE(archetype_played, 'Unknown')", connection.fake_cursor.command)
        self.assertIn("ORDER BY", connection.fake_cursor.command)


if __name__ == "__main__":
    unittest.main()
