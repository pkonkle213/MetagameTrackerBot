import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from custom_errors import KnownError
from services import command_error_service


class CommandErrorServiceTests(unittest.IsolatedAsyncioTestCase):
    def make_interaction(self, response_error=None):
        return SimpleNamespace(
            response=SimpleNamespace(
                send_message=AsyncMock(side_effect=response_error)
            ),
            followup=SimpleNamespace(send=AsyncMock()),
        )

    async def test_known_error_is_shown_without_internal_report(self):
        bot = Mock()
        interaction = self.make_interaction()

        with patch.object(
            command_error_service, "MessageChannel", new=AsyncMock()
        ) as message_channel:
            await command_error_service.Error(
                bot, interaction, KnownError("Please choose a valid event.")
            )

        interaction.response.send_message.assert_awaited_once_with(
            "Please choose a valid event.", ephemeral=True
        )
        message_channel.assert_not_awaited()

    async def test_reporting_failure_does_not_block_safe_user_response(self):
        bot = Mock()
        interaction = self.make_interaction()
        internal_error = RuntimeError("private database details")

        with (
            patch.object(
                command_error_service,
                "MessageChannel",
                new=AsyncMock(side_effect=RuntimeError("channel unavailable")),
            ),
            self.assertLogs(command_error_service.logger, level="ERROR"),
        ):
            await command_error_service.Error(bot, interaction, internal_error)

        interaction.response.send_message.assert_awaited_once()
        message = interaction.response.send_message.await_args.args[0]
        self.assertIn("Something unexpected went wrong", message)
        self.assertNotIn("private database details", message)

    async def test_uses_followup_when_initial_response_was_already_sent(self):
        bot = Mock()
        interaction = self.make_interaction(
            response_error=RuntimeError("already responded")
        )

        with patch.object(command_error_service, "MessageChannel", new=AsyncMock()):
            await command_error_service.Error(
                bot, interaction, KnownError("No event was selected.")
            )

        interaction.followup.send.assert_awaited_once_with(
            "No event was selected.", ephemeral=True
        )


if __name__ == "__main__":
    unittest.main()
