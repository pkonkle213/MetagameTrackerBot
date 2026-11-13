import unittest
from unittest.mock import AsyncMock, patch

from data.claim_result_data import GetEventReportedPercentage, UpdateEvent


class FakeCursor:
    def __init__(self, one):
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


class FakeConnection:
    def __init__(self, one):
        self.fake_cursor = FakeCursor(one)
        self.commit_count = 0

    def cursor(self, **kwargs):
        return self.fake_cursor

    async def commit(self):
        self.commit_count += 1

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class ClaimResultRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_percentage_query_returns_zero_as_a_valid_result(self):
        connection = FakeConnection(0.0)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await GetEventReportedPercentage(42)

        connect.assert_awaited_once()
        self.assertEqual(result, 0.0)
        self.assertEqual(connection.fake_cursor.parameters, [42])

    async def test_missing_percentage_is_returned_for_service_handling(self):
        connection = FakeConnection(None)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ):
            result = await GetEventReportedPercentage(42)

        self.assertIsNone(result)

    async def test_event_update_returns_id_and_commits(self):
        connection = FakeConnection(42)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await UpdateEvent(42, 3)

        connect.assert_awaited_once()
        self.assertEqual(result, 42)
        self.assertEqual(connection.fake_cursor.parameters, [3, 42])
        self.assertEqual(connection.commit_count, 1)

    async def test_missing_event_update_is_returned_for_service_handling(self):
        connection = FakeConnection(None)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ):
            result = await UpdateEvent(42, 3)

        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
