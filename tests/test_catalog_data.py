import unittest
from unittest.mock import AsyncMock, patch

from data.formats_data import AddFormatMap, GetFormatsByGameId
from data.games_data import AddGameMap, GetAllGames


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
        self.committed = False

    def cursor(self, **kwargs):
        return self.fake_cursor

    async def commit(self):
        self.committed = True

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class CatalogRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_get_formats_filters_by_game_and_returns_rows(self):
        rows = [object()]
        connection = FakeConnection(rows=rows)

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ):
            result = await GetFormatsByGameId(type("GameRef", (), {"id": 7})())

        self.assertEqual(result, rows)
        self.assertEqual(connection.fake_cursor.parameters, [7])
        self.assertIn("ORDER BY", connection.fake_cursor.command)

    async def test_add_format_map_commits_and_reports_returned_row(self):
        connection = FakeConnection(one=(1,))

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ):
            result = await AddFormatMap(123, 4, 5)

        self.assertTrue(result)
        self.assertTrue(connection.committed)
        self.assertEqual(connection.fake_cursor.parameters, [123, 4, 5])
        self.assertNotIn("123", connection.fake_cursor.command)
        self.assertIn("ON CONFLICT", connection.fake_cursor.command)

    async def test_get_all_games_returns_rows_in_name_order(self):
        rows = [object()]
        connection = FakeConnection(rows=rows)

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ):
            result = await GetAllGames()

        self.assertEqual(result, rows)
        self.assertIn("ORDER BY", connection.fake_cursor.command)

    async def test_add_game_map_uses_parameters_and_reports_returned_row(self):
        connection = FakeConnection(one=(1,))

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ):
            result = await AddGameMap(123, 4, 5)

        self.assertTrue(result)
        self.assertEqual(connection.fake_cursor.parameters, (123, 4, 5))
        self.assertIn("SET game_id = EXCLUDED.game_id", connection.fake_cursor.command)

    async def test_add_game_map_returns_false_when_insert_returns_no_row(self):
        connection = FakeConnection(one=None)

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ):
            result = await AddGameMap(123, 4, 5)

        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()
