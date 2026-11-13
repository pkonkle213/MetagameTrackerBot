import unittest
from unittest.mock import AsyncMock, patch

from data.commands_data import (
    CommandAccessContext,
    GetHereCommands,
    GetUserCommands,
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


class CommandDataRepositoryTests(unittest.IsolatedAsyncioTestCase):
    def make_context(self):
        return CommandAccessContext(
            is_store=True,
            is_hub=False,
            has_game=True,
            has_format=True,
            user_is_submitter=True,
            user_is_store=True,
            user_is_paid=False,
            store_is_paid=False,
            hub_is_paid=True,
        )

    async def run_query(self, query, rows):
        connection = FakeConnection(rows)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await query(self.make_context())

        connect.assert_awaited_once()
        return result, connection.fake_cursor.command, connection.fake_cursor.parameters

    async def test_here_commands_share_access_filters_without_paid_filtering(self):
        rows = [("/deck", "Requires paid store")]
        result, command, parameters = await self.run_query(GetHereCommands, rows)

        self.assertEqual(result, rows)
        self.assertEqual(parameters, [True, False, True, True, True, True])
        self.assertIn("CASE", command)
        self.assertIn("store_use = TRUE", command)
        self.assertIn("requires_mtsubmitter_role <= %s", command)
        self.assertNotIn("AND requires_paid_user <= %s", command)

    async def test_user_commands_add_paid_access_filters(self):
        rows = [("/events", "View events")]
        result, command, parameters = await self.run_query(GetUserCommands, rows)

        self.assertEqual(result, rows)
        self.assertEqual(
            parameters,
            [True, False, True, True, True, True, False, False, True],
        )
        self.assertIn("AND requires_paid_user <= %s", command)
        self.assertIn("AND requires_paid_store <= %s", command)
        self.assertIn("AND requires_paid_hub <= %s", command)

    async def test_empty_results_are_returned_for_service_layer_handling(self):
        result, _, _ = await self.run_query(GetHereCommands, [])

        self.assertEqual(result, [])


if __name__ == "__main__":
    unittest.main()
