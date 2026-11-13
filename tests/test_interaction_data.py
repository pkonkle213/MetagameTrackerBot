import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from data.interaction_data import GetInteractionObjects, interaction_row


class FakeCursor:
    def __init__(self, one=None):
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
    def __init__(self, one=None):
        self.fake_cursor = FakeCursor(one)

    def cursor(self, **kwargs):
        return self.fake_cursor

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, traceback):
        return False


class InteractionDataTests(unittest.IsolatedAsyncioTestCase):
    async def test_query_uses_guild_category_and_channel_ids(self):
        result_row = SimpleNamespace(store_name="Community Store")
        connection = FakeConnection(result_row)

        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ) as connect:
            result = await GetInteractionObjects(10, 20, 30)

        connect.assert_awaited_once()
        self.assertEqual(result, result_row)
        self.assertEqual(connection.fake_cursor.parameters, [10, 20, 30])

    async def test_query_returns_none_when_context_is_unregistered(self):
        connection = FakeConnection()
        with patch(
            "infrastructure.database.AsyncConnection.connect",
            new=AsyncMock(return_value=connection),
        ):
            result = await GetInteractionObjects(10, 20, 30)
        self.assertIsNone(result)

    async def test_interaction_row_builds_context_objects_from_selected_fields(self):
        result = interaction_row(
            store_discord_id=11,
            store_discord_name="Store Guild",
            store_name="Store",
            store_owner_id=12,
            store_owner_name="Owner",
            store_address="Address",
            used_for_data=True,
            store_region_id=13,
            store_is_paid=True,
            hub_discord_id=0,
            hub_discord_name="",
            hub_name="",
            hub_owner_id=0,
            hub_owner_name="",
            hub_game_lock=0,
            hub_format_lock=0,
            hub_is_paid=False,
            hub_region_id=0,
            hub_invite="",
            game_id=14,
            game_name="Game",
            format_id=15,
            format_name="Format",
            last_ban_update=date(2026, 1, 1),
            is_limited=False,
            moxfield_check="standard",
            region_id=13,
            region_name="Region",
        )

        self.assertEqual(result.store.discord_id, 11)
        self.assertIsNone(result.hub)
        self.assertEqual(result.game.id, 14)
        self.assertEqual(result.format.id, 15)
        self.assertEqual(result.region.id, 13)


if __name__ == "__main__":
    unittest.main()
