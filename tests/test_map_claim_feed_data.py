import unittest
from unittest.mock import AsyncMock, patch

from data.map_claim_feed_data import AddClaimFeedMap, GetArchetypeFeed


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


class ClaimFeedRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_insert_returns_mapped_feed_and_commits(self):
        mapped_feed = (1, 2, 3)
        connection = FakeConnection(mapped_feed)

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await AddClaimFeedMap(1, 2, 3)

        connect.assert_awaited_once()
        self.assertEqual(result, mapped_feed)
        self.assertEqual(connection.fake_cursor.parameters, [1, 2, 3])
        self.assertEqual(connection.commit_count, 1)

    async def test_missing_insert_result_returns_none(self):
        connection = FakeConnection(None)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ):
            result = await AddClaimFeedMap(1, 2, 3)

        self.assertIsNone(result)

    async def test_get_archetype_feed_returns_channel_id(self):
        connection = FakeConnection(42)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await GetArchetypeFeed(1, 3)

        connect.assert_awaited_once()
        self.assertEqual(result, 42)
        self.assertEqual(connection.fake_cursor.parameters, [1, 3])


if __name__ == "__main__":
    unittest.main()
