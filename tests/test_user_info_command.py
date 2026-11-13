import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from commands.context_user_info_command import UserInfoCommand


class UserInfoCommandTests(unittest.IsolatedAsyncioTestCase):
    async def test_unexpected_service_error_uses_shared_error_handler(self):
        command = UserInfoCommand(Mock())
        interaction = SimpleNamespace(
            response=SimpleNamespace(defer=AsyncMock()),
            extras={"db_object": object()},
            followup=SimpleNamespace(send=AsyncMock()),
        )
        failure = RuntimeError("private database detail")

        with (
            patch(
                "commands.context_user_info_command.GetUserData",
                new=AsyncMock(side_effect=failure),
            ),
            patch(
                "commands.context_user_info_command.Error",
                new=AsyncMock(),
            ) as handle_error,
        ):
            await command.GetUserInfo(interaction, Mock())

        handle_error.assert_awaited_once_with(command.bot, interaction, failure)


if __name__ == "__main__":
    unittest.main()
