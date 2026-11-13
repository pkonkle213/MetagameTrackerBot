import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.store_attendance_data import (
    GetHubAttendance,
    GetStoreAttendance,
    GetStoreAttendanceGraph,
)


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


class StoreAttendanceRepositoryTests(unittest.IsolatedAsyncioTestCase):
    def make_dates(self):
        return date(2026, 1, 1), date(2026, 12, 31)

    async def run_query(self, query, *args):
        rows = [("row",)]
        connection = FakeConnection(rows)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await query(*args)

        connect.assert_awaited_once()
        self.assertEqual(result, rows)
        return connection.fake_cursor

    async def test_hub_attendance_uses_hub_channel_when_region_is_missing(self):
        start_date, end_date = self.make_dates()
        cursor = await self.run_query(
            GetHubAttendance,
            SimpleNamespace(discord_id=10),
            None,
            SimpleNamespace(id=20),
            None,
            start_date,
            end_date,
        )

        self.assertEqual(
            cursor.parameters,
            [start_date, end_date, 20, 10],
        )
        self.assertIn("rcm.discord_id = %s", cursor.command)
        self.assertIn("AS format_name", cursor.command)

    async def test_hub_attendance_uses_region_and_format_filters_when_present(self):
        start_date, end_date = self.make_dates()
        cursor = await self.run_query(
            GetHubAttendance,
            SimpleNamespace(discord_id=10),
            SimpleNamespace(id=30),
            SimpleNamespace(id=20),
            SimpleNamespace(id=40),
            start_date,
            end_date,
        )

        self.assertEqual(cursor.parameters, [start_date, end_date, 20, 40, 30])
        self.assertIn("s.region_id = %s", cursor.command)
        self.assertIn("e.format_id = %s", cursor.command)

    async def test_store_attendance_includes_format_column_when_unfiltered(self):
        start_date, end_date = self.make_dates()
        cursor = await self.run_query(
            GetStoreAttendance,
            SimpleNamespace(discord_id=10),
            SimpleNamespace(id=20),
            None,
            start_date,
            end_date,
        )

        self.assertEqual(cursor.parameters, [start_date, end_date, 20, 10])
        select_clause = cursor.command.split("FROM", 1)[0]
        self.assertIn("f.format_name", select_clause)
        self.assertIn("f.format_name", cursor.command.split("GROUP BY", 1)[1])

    async def test_store_attendance_filters_by_selected_format(self):
        start_date, end_date = self.make_dates()
        cursor = await self.run_query(
            GetStoreAttendance,
            SimpleNamespace(discord_id=10),
            SimpleNamespace(id=20),
            SimpleNamespace(id=40),
            start_date,
            end_date,
        )

        self.assertEqual(cursor.parameters, [start_date, end_date, 20, 40, 10])
        self.assertIn("e.format_id = %s", cursor.command)
        self.assertNotIn("f.format_name", cursor.command.split("FROM", 1)[0])

    async def test_attendance_graph_keeps_optional_game_and_format_filters(self):
        start_date, end_date = self.make_dates()
        cursor = await self.run_query(
            GetStoreAttendanceGraph,
            SimpleNamespace(discord_id=10),
            SimpleNamespace(id=20),
            SimpleNamespace(id=40),
            start_date,
            end_date,
        )

        self.assertEqual(cursor.parameters, [start_date, end_date, 10, 20, 40])
        self.assertIn("e.game_id = %s", cursor.command)
        self.assertIn("e.format_id = %s", cursor.command)


if __name__ == "__main__":
    unittest.main()
