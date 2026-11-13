import unittest
from unittest.mock import AsyncMock, Mock, patch

import discord_messages
import settings


class MessageChannelTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_channel_is_reported_to_the_bot_owner(self):
        bot = Mock()
        server = Mock()
        server.get_channel.return_value = None
        bot.get_guild.return_value = server

        with patch.object(
            discord_messages, "MessageUser", new=AsyncMock()
        ) as message_user:
            await discord_messages.MessageChannel(bot, "hello", 10, 20)

        message_user.assert_awaited_once_with(
            bot,
            "A user ran into an error:\nhello\nError: Channel 20 not found",
            settings.PHILID,
        )

    async def test_discord_delivery_failure_propagates(self):
        class FakeTextChannel:
            send = AsyncMock(side_effect=RuntimeError("Discord is unavailable"))

        channel = FakeTextChannel()
        server = Mock()
        server.get_channel.return_value = channel
        bot = Mock()
        bot.get_guild.return_value = server

        with (
            patch.object(discord_messages.discord, "TextChannel", FakeTextChannel),
            patch.object(
                discord_messages, "MessageUser", new=AsyncMock()
            ) as message_user,
        ):
            with self.assertRaisesRegex(RuntimeError, "Discord is unavailable"):
                await discord_messages.MessageChannel(bot, "hello", 10, 20)

        message_user.assert_not_awaited()
        channel.send.assert_awaited_once_with("hello")


if __name__ == "__main__":
    unittest.main()
