import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from data.hubs_data import AddRegionMap, GetHub, GetRegions, RegionMap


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

    async def fetchall(self):
        return self.rows

    async def fetchone(self):
        return self.one


class FakeConnection:
    def __init__(self, rows=None, one=None):
        self.fake_cursor = FakeCursor(rows, one)
        self.commit_count = 0

    def cursor(self, **kwargs):
        return self.fake_cursor

    async def commit(self):
        self.commit_count += 1

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class HubsRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def run_query(self, query, *args, rows=None, one=None):
        connection = FakeConnection(rows, one)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await query(*args)
        connect.assert_awaited_once()
        return result, connection

    async def test_regions_lookup_returns_rows_in_name_order(self):
        rows = [object()]
        result, connection = await self.run_query(GetRegions, rows=rows)

        self.assertEqual(result, rows)
        self.assertIn("ORDER BY", connection.fake_cursor.command)

    async def test_hub_lookup_uses_discord_id_and_keeps_missing_error(self):
        hub = SimpleNamespace(discord_id=123)
        result, connection = await self.run_query(GetHub, 123, one=hub)
        self.assertEqual(result, hub)
        self.assertEqual(connection.fake_cursor.parameters, [123])

        with self.assertRaisesRegex(KnownError, "No hub found"):
            await self.run_query(GetHub, 123)

    async def test_region_map_commits_and_returns_mapping(self):
        mapping = RegionMap(123, 456, 7)
        result, connection = await self.run_query(
            AddRegionMap,
            SimpleNamespace(discord_id=123),
            456,
            SimpleNamespace(id=7),
            one=mapping,
        )

        self.assertEqual(result, mapping)
        self.assertEqual(connection.commit_count, 1)
        self.assertIn("ON CONFLICT", connection.fake_cursor.command)

    async def test_region_map_keeps_missing_result_error(self):
        with self.assertRaisesRegex(KnownError, "Failed to map region"):
            await self.run_query(
                AddRegionMap,
                SimpleNamespace(discord_id=123),
                456,
                SimpleNamespace(id=7),
            )


if __name__ == "__main__":
    unittest.main()
