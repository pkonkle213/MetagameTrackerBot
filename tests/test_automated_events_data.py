import unittest
from unittest.mock import AsyncMock, patch

from data.automated_events_data import StaleEvents, ThreeDayOldEvents


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows
        self.command = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def execute(self, command):
        self.command = command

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


class AutomatedEventsRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_stale_event_query_uses_shared_boundary_and_three_day_window(self):
        rows = [StaleEvents(123, 81, False, 1, 2, 456, True)]
        connection = FakeConnection(rows)

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await ThreeDayOldEvents()

        connect.assert_awaited_once()
        self.assertEqual(result, rows)
        self.assertIn("INTERVAL '3 days'", connection.fake_cursor.command)
        self.assertIn("events_reported", connection.fake_cursor.command)


if __name__ == "__main__":
    unittest.main()
