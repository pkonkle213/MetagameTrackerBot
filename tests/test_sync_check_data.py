import unittest
from unittest.mock import AsyncMock, patch

from data.sync_check_data import GetFive6Users, GetHubs, GetPaidUsers, GetStores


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


class SyncCheckRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def run_query(self, query, rows, *args):
        connection = FakeConnection(rows)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await query(*args)

        connect.assert_awaited_once()
        return result, connection.fake_cursor

    async def test_five6_users_are_scoped_to_configured_store(self):
        with patch("data.sync_check_data.FIVE6STOREID", 456):
            result, cursor = await self.run_query(GetFive6Users, [7, 8])

        self.assertEqual(result, [7, 8])
        self.assertEqual(cursor.parameters, [456])
        self.assertIn("discord_id = %s", cursor.command)

    async def test_paid_users_returns_active_player_subscriptions(self):
        result, cursor = await self.run_query(GetPaidUsers, [7])

        self.assertEqual(result, [7])
        self.assertIsNone(cursor.parameters)
        self.assertIn("subscription_level = 'player'", cursor.command)
        self.assertIn("range_end >= NOW()", cursor.command)

    async def test_stores_filter_paid_rows_only_when_requested(self):
        result, cursor = await self.run_query(GetStores, [123], True)

        self.assertEqual(result, [123])
        self.assertEqual(cursor.parameters, [True])
        self.assertIn("WHERE (%s = FALSE OR is_paid = TRUE)", cursor.command)

    async def test_unfiltered_store_list_includes_unpaid_rows(self):
        result, cursor = await self.run_query(GetStores, [123, 456])

        self.assertEqual(result, [123, 456])
        self.assertEqual(cursor.parameters, [False])

    async def test_hubs_filter_paid_rows_only_when_requested(self):
        result, cursor = await self.run_query(GetHubs, [789], True)

        self.assertEqual(result, [789])
        self.assertEqual(cursor.parameters, [True])
        self.assertIn("FROM hubs_view", cursor.command)


if __name__ == "__main__":
    unittest.main()
