import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, call, patch

from services import message_hubs_services
from settings import BOTGUILDID, ERRORCHANNELID, PHILID


class MessageHubsTests(unittest.IsolatedAsyncioTestCase):
    async def test_failed_hub_is_logged_and_does_not_block_later_hubs(self):
        bot = Mock()
        event = SimpleNamespace(id=10)
        hubs = [
            SimpleNamespace(discord_id=100, channel_id=110),
            SimpleNamespace(discord_id=200, channel_id=220),
        ]
        message_channel = AsyncMock(
            side_effect=[RuntimeError("delivery failed"), None, None]
        )

        with (
            patch.object(
                message_hubs_services, "GetAllHubs", new=AsyncMock(return_value=hubs)
            ),
            patch.object(
                message_hubs_services, "MessageChannel", new=message_channel
            ),
            patch.object(
                message_hubs_services, "MessageUser", new=AsyncMock()
            ) as message_user,
            self.assertLogs(message_hubs_services.logger, level="ERROR"),
        ):
            await message_hubs_services.MessageHubs(bot, event, "New event")

        self.assertEqual(
            message_channel.await_args_list,
            [
                call(bot, "New event", 100, 110),
                call(bot, "delivery failed", BOTGUILDID, ERRORCHANNELID),
                call(bot, "New event", 200, 220),
            ],
        )
        message_user.assert_awaited_once_with(
            bot, "Error messaging hub 100: delivery failed", PHILID
        )

    async def test_known_lookup_error_is_a_logged_noop(self):
        bot = Mock()
        event = SimpleNamespace(id=10)

        with (
            patch.object(
                message_hubs_services,
                "GetAllHubs",
                new=AsyncMock(side_effect=message_hubs_services.KnownError("No hubs")),
            ),
            patch.object(
                message_hubs_services, "MessageChannel", new=AsyncMock()
            ) as message_channel,
            patch.object(message_hubs_services, "MessageUser", new=AsyncMock()),
            self.assertLogs(message_hubs_services.logger, level="DEBUG"),
        ):
            await message_hubs_services.MessageHubs(bot, event, "New event")

        message_channel.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
