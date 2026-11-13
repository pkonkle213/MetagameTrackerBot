import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.get_user_info_data import (
    GetAttendanceRate,
    GetLastArchetype,
    GetMostPlayed,
    GetWinPercentage,
)


class FakeCursor:
    def __init__(self, one=None, rows=None):
        self.one = one
        self.rows = rows or []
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
    def __init__(self, one=None, rows=None):
        self.fake_cursor = FakeCursor(one, rows)

    def cursor(self, **kwargs):
        return self.fake_cursor

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class UserInfoRepositoryTests(unittest.IsolatedAsyncioTestCase):
    def make_scope(self):
        return 17, SimpleNamespace(discord_id=11), SimpleNamespace(id=12), SimpleNamespace(id=13)

    async def run_scalar_query(self, query, result):
        connection = FakeConnection(one=result)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            output = await query(*self.make_scope())

        connect.assert_awaited_once()
        return output, connection.fake_cursor

    async def test_attendance_query_keeps_store_game_format_and_user_scope(self):
        result, cursor = await self.run_scalar_query(GetAttendanceRate, 0.0)

        self.assertEqual(result, 0.0)
        self.assertEqual(cursor.parameters, [11, 12, 13, 17])

    async def test_win_percentage_returns_missing_data_without_raising(self):
        result, cursor = await self.run_scalar_query(GetWinPercentage, None)

        self.assertIsNone(result)
        self.assertEqual(cursor.parameters, [11, 17, 13, 12])

    async def test_last_archetype_returns_missing_data_without_raising(self):
        result, cursor = await self.run_scalar_query(GetLastArchetype, None)

        self.assertIsNone(result)
        self.assertEqual(cursor.parameters, [11, 17, 13, 12])

    async def test_most_played_returns_rows_scoped_to_user_context(self):
        rows = [SimpleNamespace(archetype_played="Control")]
        connection = FakeConnection(rows=rows)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await GetMostPlayed(*self.make_scope())

        connect.assert_awaited_once()
        self.assertEqual(result, rows)
        self.assertEqual(connection.fake_cursor.parameters, [11, 17, 13, 12])


if __name__ == "__main__":
    unittest.main()
