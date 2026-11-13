import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.store_data import (
    AddDiscord,
    AddStore,
    DeleteStore,
    GetArchetypeFeed,
    GetFormatMapByEvent,
    GetStoresWithOwners,
    UpdateApprovedHubs,
    UpdateHub,
    UpdateStore,
)


class FakeCursor:
    def __init__(self, rows=None, one=None, fail_on_execute=None):
        self.rows = rows or []
        self.one = one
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
            raise RuntimeError("write failed")

    async def fetchone(self):
        return self.one

    async def fetchall(self):
        return self.rows


class FakeConnection:
    def __init__(self, rows=None, one=None, fail_on_execute=None):
        self.fake_cursor = FakeCursor(rows, one, fail_on_execute)
        self.commit_count = 0
        self.transaction_state = None

    def cursor(self, **kwargs):
        return self.fake_cursor

    async def commit(self):
        self.commit_count += 1

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False

    def transaction(self):
        connection = self

        class FakeTransaction:
            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc, traceback):
                connection.transaction_state = "rolled_back" if exc_type else "committed"
                return False

        return FakeTransaction()


class StoreRepositoryTests(unittest.IsolatedAsyncioTestCase):
    async def run_query(self, query, *args, rows=None, one=None, fail_on_execute=None):
        connection = FakeConnection(rows, one, fail_on_execute)
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await query(*args)
        connect.assert_awaited_once()
        return result, connection

    def interaction(self):
        owner = SimpleNamespace(name="Owner")
        guild = SimpleNamespace(name="Store Guild", owner_id=98, owner=owner)
        return SimpleNamespace(guild=guild)

    async def test_store_list_and_archetype_feed_reads(self):
        rows = [object()]
        result, connection = await self.run_query(GetStoresWithOwners, rows=rows)
        self.assertEqual(result, rows)
        self.assertIn("ORDER BY", connection.fake_cursor.commands[0])

        result, connection = await self.run_query(
            GetArchetypeFeed, 123, 4, one=567
        )
        self.assertEqual(result, 567)
        self.assertEqual(connection.fake_cursor.parameters, [[123, 4]])

        result, _ = await self.run_query(GetArchetypeFeed, 123, 4)
        self.assertIsNone(result)

    async def test_format_map_lookup_parameterizes_event_filters(self):
        event = SimpleNamespace(id=81, discord_id=123, format_id=4)
        mapping = SimpleNamespace(channel_id=456)
        result, connection = await self.run_query(
            GetFormatMapByEvent, event, one=mapping
        )
        self.assertEqual(result, mapping)
        self.assertEqual(connection.fake_cursor.parameters, [[123, 4]])

        result, _ = await self.run_query(GetFormatMapByEvent, event)
        self.assertIsNone(result)

    async def test_discord_and_store_creation_commit_and_return_ids(self):
        result, connection = await self.run_query(
            AddDiscord, 123, "Guild", 98, "Owner", one=123
        )
        self.assertEqual(result, 123)
        self.assertEqual(connection.commit_count, 1)
        self.assertEqual(
            connection.fake_cursor.parameters,
            [[123, "Guild", 98, "Owner", "Guild", 98, "Owner"]],
        )
        result, _ = await self.run_query(
            AddDiscord, 123, "Guild", 98, "Owner"
        )
        self.assertIsNone(result)

        result, connection = await self.run_query(AddStore, 123, one=123)
        self.assertEqual(result, 123)
        self.assertEqual(connection.fake_cursor.parameters, [[123]])
        self.assertEqual(connection.commit_count, 1)
        result, _ = await self.run_query(AddStore, 123)
        self.assertIsNone(result)

    async def test_update_hub_returns_none_when_hub_is_missing(self):
        result, connection = await self.run_query(
            UpdateHub, self.interaction(), 123, "Hub", "https://invite"
        )
        self.assertIsNone(result)
        self.assertEqual(len(connection.fake_cursor.commands), 1)

    async def test_update_hub_updates_records_in_one_connection(self):
        interaction = self.interaction()
        result, connection = await self.run_query(
            UpdateHub, interaction, 123, "Hub", "https://invite", one=123
        )

        self.assertEqual(result, 123)
        self.assertEqual(connection.commit_count, 0)
        self.assertEqual(len(connection.fake_cursor.commands), 2)
        self.assertEqual(
            connection.fake_cursor.parameters,
            [
                ["Hub", "https://invite", 123],
                ["Store Guild", 98, "Owner", 123],
            ],
        )

    async def test_update_store_returns_none_when_store_is_missing(self):
        result, connection = await self.run_query(
            UpdateStore,
            self.interaction(),
            SimpleNamespace(discord_id=123),
            "Store",
            "Address",
            None,
            None,
        )
        self.assertIsNone(result)
        self.assertEqual(len(connection.fake_cursor.commands), 1)

    async def test_update_store_keeps_optional_melee_fields(self):
        store = SimpleNamespace(discord_id=123)
        result, connection = await self.run_query(
            UpdateStore,
            self.interaction(),
            store,
            "Store",
            "Address",
            "client",
            "secret",
            one=123,
        )

        self.assertEqual(result, 123)
        self.assertEqual(connection.commit_count, 0)
        self.assertEqual(
            connection.fake_cursor.parameters,
            [
                ["Store", "Address", "client", "secret", 123],
                ["Store Guild", 98, "Owner", 123],
            ],
        )

    async def test_approved_hub_update_parameterizes_atomic_replace(self):
        store = SimpleNamespace(discord_id=123, region_id=5)
        game = SimpleNamespace(id=4)
        format = SimpleNamespace(id=6)

        result, connection = await self.run_query(
            UpdateApprovedHubs, store, game, format, [7, 8]
        )
        self.assertTrue(result)
        self.assertEqual(connection.transaction_state, "committed")
        self.assertEqual(
            connection.fake_cursor.parameters,
            [[123, 4, 6, 5], [123, 5, 4, 6, [7, 8]]],
        )
        self.assertIn(
            "IS NOT DISTINCT FROM", connection.fake_cursor.commands[0]
        )

        with self.assertLogs("data.store_data", level="ERROR") as logs:
            result, connection = await self.run_query(
                UpdateApprovedHubs,
                store,
                game,
                format,
                [7],
                fail_on_execute=2,
            )
        self.assertFalse(result)
        self.assertIn("Unable to replace approved hubs", logs.output[0])
        self.assertEqual(connection.transaction_state, "rolled_back")

    async def test_delete_store_commits_and_reports_row_presence(self):
        result, connection = await self.run_query(DeleteStore, 123, one=True)
        self.assertTrue(result)
        self.assertEqual(connection.fake_cursor.parameters, [[123]])
        self.assertEqual(connection.commit_count, 1)

        result, _ = await self.run_query(DeleteStore, 123)
        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()
