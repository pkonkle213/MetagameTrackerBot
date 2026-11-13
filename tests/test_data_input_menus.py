import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.data_input_menus import GetEventTypes, GetPreviousEvents
from tuple_conversions import EventType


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


class EventInputMenuRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def run_query(self, query, *args, rows):
        connection = FakeConnection(rows)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await query(*args)
        connect.assert_awaited_once()
        return result, connection.fake_cursor

    async def test_previous_events_keeps_context_interval_and_sort_order(self):
        rows = [object()]
        result, cursor = await self.run_query(
            GetPreviousEvents,
            SimpleNamespace(discord_id=11),
            SimpleNamespace(id=2),
            SimpleNamespace(id=3),
            1,
            4,
            True,
            rows=rows,
        )

        self.assertEqual(result, rows)
        self.assertIn("s.discord_id = 11", cursor.command)
        self.assertIn("e.game_id = 2", cursor.command)
        self.assertIn("e.format_id = 3", cursor.command)
        self.assertIn("INTERVAL '4 weeks'", cursor.command)
        self.assertIn("e.event_type_id = 1", cursor.command)
        self.assertIn("ORDER BY", cursor.command)
        self.assertIn("e.event_date DESC", cursor.command)

    async def test_event_types_keeps_discord_game_and_format_parameters(self):
        rows = [EventType(1, "Standard", 4)]
        result, cursor = await self.run_query(
            GetEventTypes,
            11,
            SimpleNamespace(id=2),
            SimpleNamespace(id=3),
            rows=rows,
        )

        self.assertEqual(result, rows)
        self.assertEqual(cursor.parameters, [11, 2, 3])
        self.assertIn("event_types", cursor.command)


if __name__ == "__main__":
    unittest.main()
