import unittest
from unittest.mock import AsyncMock, patch

from data.command_invocations_data import (
    EnsureCommandInvocationsTable,
    LogCommandInvocation,
)


class FakeCursor:
    def __init__(self):
        self.commands = []
        self.parameters = []

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    async def execute(self, command, parameters=None):
        self.commands.append(command)
        self.parameters.append(parameters)


class FakeConnection:
    def __init__(self):
        self.fake_cursor = FakeCursor()

    def cursor(self, **kwargs):
        return self.fake_cursor

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class CommandInvocationsRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_table_setup_runs_create_and_alter_statements(self):
        connection = FakeConnection()

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            await EnsureCommandInvocationsTable()

        connect.assert_awaited_once()
        self.assertEqual(len(connection.fake_cursor.commands), 2)
        self.assertIn("CREATE TABLE IF NOT EXISTS", connection.fake_cursor.commands[0])
        self.assertIn("ALTER TABLE command_invocations", connection.fake_cursor.commands[1])

    async def test_command_invocation_log_keeps_all_fields(self):
        connection = FakeConnection()

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await LogCommandInvocation(
                123,
                "leaderboard",
                456,
                789,
                321,
                True,
                False,
            )

        connect.assert_awaited_once()
        self.assertIsNone(result)
        self.assertEqual(
            connection.fake_cursor.parameters,
            [(123, "leaderboard", 456, 789, 321, True, False)],
        )


if __name__ == "__main__":
    unittest.main()
