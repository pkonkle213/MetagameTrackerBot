import unittest
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from data.commands_data import GetHereCommands, GetUserCommands


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows
        self.command = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def execute(self, command, parameters=None):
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


class CommandDataRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def run_query(self, query, rows, *args):
        connection = FakeConnection(rows)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await query(*args)

        connect.assert_awaited_once()
        return result, connection.fake_cursor.command

    async def test_here_commands_keep_context_and_role_filters(self):
        rows = [("/deck", "Requires paid store")]
        result, command = await self.run_query(
            GetHereCommands,
            rows,
            True,
            False,
            True,
            True,
            False,
            True,
            True,
            False,
            False,
            True,
        )

        self.assertEqual(result, rows)
        self.assertIn("WHEN True THEN store_use = TRUE", command)
        self.assertIn("requires_game <= True", command)
        self.assertIn("requires_format <= True", command)
        self.assertIn("requires_mtstore_role <= True", command)
        self.assertIn("requires_mtsubmitter_role <= True", command)

    async def test_user_commands_keep_paid_access_filters(self):
        rows = [("/events", "View events")]
        result, command = await self.run_query(
            GetUserCommands,
            rows,
            False,
            True,
            False,
            True,
            False,
            False,
            True,
            True,
            False,
            True,
        )

        self.assertEqual(result, rows)
        self.assertIn("WHEN False THEN store_use = TRUE", command)
        self.assertIn("WHEN True THEN hub_use = TRUE", command)
        self.assertIn("requires_paid_user <= True", command)
        self.assertIn("requires_paid_store <= False", command)
        self.assertIn("requires_paid_hub <= True", command)

    async def test_empty_command_list_still_raises_known_error(self):
        with (
            patch(
                "infrastructure.database.AsyncConnection.connect",
                new=AsyncMock(return_value=FakeConnection([])),
            ),
            self.assertRaisesRegex(KnownError, "No commands found for this channel"),
        ):
            await GetHereCommands(False, False, False, False, False, False, False, False, False, False)


if __name__ == "__main__":
    unittest.main()
