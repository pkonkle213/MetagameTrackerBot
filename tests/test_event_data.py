import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.event_data import (
    CompleteEvent,
    CreateEvent,
    DeleteStandingsFromEvent,
    GetEvent,
    GetEvents,
    GetPlayersInEvent,
    UpdateEventDetails,
)


class FakeCursor:
    def __init__(self, rows=None, one=None):
        self.rows = rows or []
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

    async def fetchall(self):
        return self.rows


class FakeConnection:
    def __init__(self, rows=None, one=None):
        self.fake_cursor = FakeCursor(rows, one)
        self.commit_count = 0

    def cursor(self, **kwargs):
        return self.fake_cursor

    async def commit(self):
        self.commit_count += 1

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class EventRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def run_query(self, query, *args, rows=None, one=None):
        connection = FakeConnection(rows, one)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await query(*args)
        connect.assert_awaited_once()
        return result, connection

    async def test_complete_and_update_event_keep_return_and_commit_behavior(self):
        result, connection = await self.run_query(CompleteEvent, 81, one=81)
        self.assertTrue(result)
        self.assertEqual(connection.fake_cursor.parameters, [81])
        self.assertEqual(connection.commit_count, 1)

        result, connection = await self.run_query(
            UpdateEventDetails,
            81,
            "Friday Weekly",
            date(2026, 11, 13),
            22,
            one=81,
        )
        self.assertTrue(result)
        self.assertEqual(
            connection.fake_cursor.parameters,
            ["Friday Weekly", date(2026, 11, 13), 22, 81],
        )
        self.assertEqual(connection.commit_count, 1)

    async def test_event_lookup_uses_id_and_returns_missing_row(self):
        event = SimpleNamespace(id=81)
        result, connection = await self.run_query(GetEvent, 81, one=event)
        self.assertEqual(result, event)
        self.assertEqual(connection.fake_cursor.parameters, [81])

        result, _ = await self.run_query(GetEvent, 999)
        self.assertIsNone(result)

    async def test_event_creation_preserves_event_type_and_returns_id(self):
        event = SimpleNamespace(
            event_date=date(2026, 11, 13),
            discord_id=456,
            game_id=1,
            format_id=2,
            event_name="Friday Weekly",
            event_type_id=0,
            custom_event_id=None,
        )
        result, connection = await self.run_query(CreateEvent, event, 99, one=81)

        self.assertEqual(result, 81)
        self.assertNotIn("Friday Weekly", connection.fake_cursor.command)
        self.assertEqual(
            connection.fake_cursor.parameters,
            [
                date(2026, 11, 13),
                456,
                1,
                2,
                "Friday Weekly",
                3,
                99,
                None,
                None,
            ],
        )

        result, _ = await self.run_query(CreateEvent, event, 99)
        self.assertIsNone(result)

    async def test_players_and_standings_delete_keep_event_filter_and_commit(self):
        rows = [object()]
        result, connection = await self.run_query(GetPlayersInEvent, 81, rows=rows)
        self.assertEqual(result, rows)
        self.assertEqual(connection.fake_cursor.parameters, [81])

        _, connection = await self.run_query(DeleteStandingsFromEvent, 81)
        self.assertEqual(connection.fake_cursor.parameters, [81])
        self.assertEqual(connection.commit_count, 1)

    async def test_event_list_keeps_store_hub_region_and_submitter_ranges(self):
        game = SimpleNamespace(id=3)
        format = SimpleNamespace(id=4)
        rows = [object()]

        result, connection = await self.run_query(
            GetEvents,
            SimpleNamespace(discord_id=111),
            None,
            game,
            format,
            None,
            True,
            rows=rows,
        )
        self.assertEqual(result, rows)
        self.assertEqual(
            connection.fake_cursor.parameters, [111, None, 3, 4, None, 4, 4]
        )
        self.assertIn("make_interval(weeks => %s)", connection.fake_cursor.command)

        result, connection = await self.run_query(
            GetEvents,
            None,
            SimpleNamespace(discord_id=222),
            game,
            format,
            SimpleNamespace(id=5),
            False,
            rows=rows,
        )
        self.assertEqual(result, rows)
        self.assertEqual(
            connection.fake_cursor.parameters, [None, 222, 3, 4, 5, 2, 2]
        )
        self.assertIn("--Region Locked Hubs", connection.fake_cursor.command)
        self.assertIn("h.region_id = s.region_id", connection.fake_cursor.command)
        self.assertIn("c.region_id = h.region_id", connection.fake_cursor.command)
        self.assertIn("c.game_id = e.game_id", connection.fake_cursor.command)
        self.assertIn("c.format_id = e.format_id", connection.fake_cursor.command)


if __name__ == "__main__":
    unittest.main()
