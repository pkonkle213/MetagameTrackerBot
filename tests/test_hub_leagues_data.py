import unittest
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from data.hub_leagues_data import GetAllowedStores, UpdateAssociatedStores


class FakeCursor:
    def __init__(self, rows=None, fail_on_execute=None):
        self.rows = rows or []
        self.fail_on_execute = fail_on_execute
        self.commands = []
        self.parameters = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def execute(self, command, parameters=None):
        self.commands.append(command)
        self.parameters.append(parameters)
        if self.fail_on_execute == len(self.commands):
            raise RuntimeError("database write failed")

    async def fetchall(self):
        return self.rows


class FakeConnection:
    def __init__(self, rows=None, fail_on_execute=None):
        self.fake_cursor = FakeCursor(rows, fail_on_execute)
        self.commit_count = 0

    def cursor(self, **kwargs):
        return self.fake_cursor

    async def commit(self):
        self.commit_count += 1

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class HubLeaguesRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_allowed_store_query_filters_hub_game_and_format(self):
        rows = [object()]
        connection = FakeConnection(rows)

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ):
            result = await GetAllowedStores(
                type("HubRef", (), {"discord_id": 10})(),
                type("GameRef", (), {"id": 20})(),
                type("FormatRef", (), {"id": 30})(),
            )

        self.assertEqual(result, rows)
        self.assertEqual(connection.fake_cursor.parameters, [[10, 20, 30]])
        self.assertEqual(connection.commit_count, 1)

    async def test_allowed_store_query_keeps_empty_result_error(self):
        connection = FakeConnection()

        with (
            patch(
                "infrastructure.database.AsyncConnection.connect",
                new=AsyncMock(return_value=connection),
            ),
            self.assertRaisesRegex(KnownError, "No supported stores found"),
        ):
            await GetAllowedStores(
                type("HubRef", (), {"discord_id": 10})(),
                type("GameRef", (), {"id": 20})(),
                type("FormatRef", (), {"id": 30})(),
            )

    async def test_associated_store_update_keeps_delete_insert_and_commits(self):
        connection = FakeConnection()

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ):
            result = await UpdateAssociatedStores(7, [101, 102])

        self.assertTrue(result)
        self.assertEqual(connection.commit_count, 2)
        self.assertEqual(
            connection.fake_cursor.parameters,
            [[7], [7, [101, 102]]],
        )
        self.assertIn("DELETE FROM hub_league_stores", connection.fake_cursor.commands[0])
        self.assertIn("unnest", connection.fake_cursor.commands[1])

    async def test_associated_store_update_keeps_failure_result(self):
        connection = FakeConnection(fail_on_execute=1)

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ):
            result = await UpdateAssociatedStores(7, [101])

        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()
