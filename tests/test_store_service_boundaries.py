import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from services.store_services import AddDiscordToDatabase, AddStoreToDatabase


class StoreServiceBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_discord_insert_becomes_user_facing_error(self):
        guild = SimpleNamespace(
            id=123,
            name="Store Guild",
            owner_id=456,
            owner=SimpleNamespace(name="Owner"),
        )
        with patch(
            "services.store_services.AddDiscord",
            new=AsyncMock(return_value=None),
        ):
            with self.assertRaisesRegex(KnownError, "Unable to add discord: 123"):
                await AddDiscordToDatabase(guild)

    async def test_missing_store_insert_becomes_user_facing_error(self):
        guild = SimpleNamespace(id=123)
        with patch(
            "services.store_services.AddStore",
            new=AsyncMock(return_value=None),
        ):
            with self.assertRaisesRegex(KnownError, "Unable to add store: 123"):
                await AddStoreToDatabase(guild)


if __name__ == "__main__":
    unittest.main()
