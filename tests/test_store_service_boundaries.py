import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from custom_errors import KnownError
from services.store_registration_service import (
    AddDiscordToDatabase,
    AddStoreToDatabase,
    MapCategoriesAndChannels,
    NewStoreRegistration,
)
from services.store_role_service import AssignStoreOwnerRoleInBotGuild


class StoreServiceBoundaryTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_discord_insert_becomes_user_facing_error(self):
        guild = SimpleNamespace(
            id=123,
            name="Store Guild",
            owner_id=456,
            owner=SimpleNamespace(name="Owner"),
        )
        with patch(
            "services.store_registration_service.AddDiscord",
            new=AsyncMock(return_value=None),
        ):
            with self.assertRaisesRegex(KnownError, "Unable to add discord: 123"):
                await AddDiscordToDatabase(guild)

    async def test_missing_store_insert_becomes_user_facing_error(self):
        guild = SimpleNamespace(id=123)
        with patch(
            "services.store_registration_service.AddStore",
            new=AsyncMock(return_value=None),
        ):
            with self.assertRaisesRegex(KnownError, "Unable to add store: 123"):
                await AddStoreToDatabase(guild)

    async def test_category_mapping_failure_is_logged_and_explained(self):
        guild = SimpleNamespace(id=123, categories=[])
        with (
            patch(
                "services.store_channel_mapping_service.GetGameOptions",
                new=AsyncMock(side_effect=RuntimeError("database unavailable")),
            ),
            self.assertLogs("services.store_channel_mapping_service", level="ERROR"),
        ):
            messages, mapped = await MapCategoriesAndChannels(guild)

        self.assertFalse(mapped)
        self.assertIn("Automapping failed", messages[0])

    async def test_registration_includes_category_mapping_failure_detail(self):
        guild = SimpleNamespace(
            id=123,
            owner=SimpleNamespace(id=456),
        )
        with (
            patch(
                "services.store_registration_service.AddDiscordToDatabase",
                new=AsyncMock(return_value="Done"),
            ),
            patch(
                "services.store_registration_service.AddStoreToDatabase",
                new=AsyncMock(return_value=123),
            ),
            patch(
                "services.store_registration_service.MapCategoriesAndChannels",
                new=AsyncMock(
                    return_value=(
                        ["Automapping failed; please map manually."],
                        False,
                    )
                ),
            ),
            patch(
                "services.store_registration_service.CreateRole",
                new=AsyncMock(return_value=[]),
            ),
            patch(
                "services.store_registration_service.AssignStoreOwnerRoleInBotGuild",
                new=AsyncMock(return_value="Done"),
            ),
        ):
            result = await NewStoreRegistration(None, guild)

        self.assertIn(
            "- No categories or channels automapped",
            result,
        )
        self.assertIn(
            "Automapping failed; please map manually.",
            result,
        )
        self.assertIn("Done", result)

    async def test_registration_failure_does_not_assume_database_insert_failed(self):
        guild = SimpleNamespace(id=123)
        bot = Mock()

        with (
            patch(
                "services.store_registration_service.AddDiscordToDatabase",
                new=AsyncMock(side_effect=RuntimeError("unexpected failure")),
            ),
            patch(
                "services.store_registration_service.MessageUser", new=AsyncMock()
            ) as message_user,
        ):
            result = await NewStoreRegistration(bot, guild)

        self.assertIn("Store registration could not be completed.", result[0])
        self.assertNotIn("database", result[0].lower())
        message_user.assert_awaited_once()

    async def test_owner_role_assignment_reports_missing_bot_guild(self):
        bot = SimpleNamespace(get_guild=lambda guild_id: None)

        result = await AssignStoreOwnerRoleInBotGuild(bot, 456)

        self.assertIn("bot guild is unavailable", result)

    async def test_owner_role_assignment_reports_owner_not_in_bot_guild(self):
        bot_guild = SimpleNamespace(
            fetch_member=AsyncMock(return_value=None),
            roles=[],
        )
        bot = SimpleNamespace(get_guild=lambda guild_id: bot_guild)

        result = await AssignStoreOwnerRoleInBotGuild(bot, 456)

        self.assertIn("owner is not in the bot guild", result)

    async def test_owner_role_assignment_reports_missing_role(self):
        owner = SimpleNamespace(add_roles=AsyncMock())
        bot_guild = SimpleNamespace(
            fetch_member=AsyncMock(return_value=owner),
            roles=[],
        )
        bot = SimpleNamespace(get_guild=lambda guild_id: bot_guild)

        result = await AssignStoreOwnerRoleInBotGuild(bot, 456)

        self.assertIn("role is missing from the bot guild", result)
        owner.add_roles.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
