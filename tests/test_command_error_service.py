import os
import unittest
from unittest.mock import AsyncMock, Mock, patch

for environment_key, default_value in {
    "DATABASE_URL": "postgresql://test:test@localhost/test",
    "DISCORD_TOKEN": "test-token",
    "BOT_GUILD_ID": "1",
    "DATA_GUILD_ID": "2",
    "FIVE6_GUILD_ID": "3",
    "BOT_ERROR_ID": "4",
    "BOT_CLAIMSTREAM_ID": "5",
    "BOT_LOG_CHANNELID": "6",
    "BOT_URL_INSTALL": "https://example.com/install",
    "BOT_URL_SOP": "https://example.com/sop",
    "BOT_URL_FEEDBACK": "https://example.com/feedback",
    "PHIL_USERID": "7",
}.items():
    os.environ.setdefault(environment_key, default_value)

from services import command_error_service


class CommandErrorServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_unexpected_error_log_includes_invoking_user_and_guild_ids(self):
        interaction = Mock()
        interaction.user.id = 123456
        interaction.guild_id = 654321
        interaction.response.send_message = AsyncMock()
        interaction.followup.send = AsyncMock()
        bot = Mock()

        with patch.object(
            command_error_service,
            "MessageChannel",
            new_callable=AsyncMock,
        ) as message_channel:
            await command_error_service.Error(bot, interaction, RuntimeError("failed"))

        message = message_channel.await_args.args[1]
        self.assertIn("User ID: 123456", message)
        self.assertIn("Guild ID: 654321", message)
        self.assertIn("RuntimeError: failed", message)
        self.assertLessEqual(len(message), 2000)
        interaction.response.send_message.assert_awaited_once_with(
            "Something unexpected went wrong. It's been reported. Please try again in a few hours.",
            ephemeral=True,
        )


if __name__ == "__main__":
    unittest.main()
