import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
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

    def cursor(self, **kwargs):
        return self.fake_cursor

    async def commit(self):
        self.commit_count += 1

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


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

        with self.assertRaisesRegex(KnownError, "Unable to find archetype"):
            await self.run_query(GetArchetypeFeed, 123, 4)

    async def test_format_map_lookup_keeps_event_filter_and_missing_error(self):
        event = SimpleNamespace(id=81, discord_id=123, format_id=4)
        mapping = SimpleNamespace(channel_id=456)
        result, connection = await self.run_query(
            GetFormatMapByEvent, event, one=mapping
        )
        self.assertEqual(result, mapping)
        self.assertIn("fcm.discord_id = 123", connection.fake_cursor.commands[0])
        self.assertIn("fcm.format_id= 4", connection.fake_cursor.commands[0])

        with self.assertRaisesRegex(KnownError, "Unable to find format map"):
            await self.run_query(GetFormatMapByEvent, event)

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

        result, connection = await self.run_query(AddStore, 123, one=123)
        self.assertEqual(result, 123)
        self.assertEqual(connection.fake_cursor.parameters, [[123]])
        self.assertEqual(connection.commit_count, 1)

    async def test_update_hub_keeps_both_updates_and_commits(self):
        interaction = self.interaction()
        result, connection = await self.run_query(
            UpdateHub, interaction, 123, "Hub", "https://invite", one=123
        )

        self.assertEqual(result, 123)
        self.assertEqual(connection.commit_count, 2)
        self.assertEqual(len(connection.fake_cursor.commands), 2)
        self.assertEqual(
            connection.fake_cursor.parameters,
            [
                ["Store Guild", 98, "Owner", 123],
                ["Hub", "https://invite", 123],
            ],
        )

    async def test_update_store_keeps_optional_melee_fields_and_commits(self):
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
        self.assertEqual(connection.commit_count, 2)
        self.assertEqual(
            connection.fake_cursor.parameters,
            [
                ["Store Guild", 98, "Owner", 123],
                ["Store", "Address", "client", "secret", 123],
            ],
        )

    async def test_approved_hub_update_keeps_write_sequence_and_failure_result(self):
        store = SimpleNamespace(discord_id=123, region_id=5)
        game = SimpleNamespace(id=4)
        format = SimpleNamespace(id=6)

        result, connection = await self.run_query(
            UpdateApprovedHubs, store, game, format, [7, 8]
        )
        self.assertTrue(result)
        self.assertEqual(connection.commit_count, 2)
        self.assertEqual(connection.fake_cursor.parameters[1], [[7, 8]])

        result, _ = await self.run_query(
            UpdateApprovedHubs,
            store,
            game,
            format,
            [7],
            fail_on_execute=1,
        )
        self.assertFalse(result)

    async def test_delete_store_commits_and_reports_row_presence(self):
        result, connection = await self.run_query(DeleteStore, 123, one=True)
        self.assertTrue(result)
        self.assertIn("discord_id = 123", connection.fake_cursor.commands[0])
        self.assertEqual(connection.commit_count, 1)

        result, _ = await self.run_query(DeleteStore, 123)
        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()
