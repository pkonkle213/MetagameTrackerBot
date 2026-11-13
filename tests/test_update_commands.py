import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from commands.update_commands import UpdateCommands


class UpdatePlayerNamesCommandTests(unittest.IsolatedAsyncioTestCase):
    async def _run_command(self, is_submitted):
        command = UpdateCommands(object())
        interaction = SimpleNamespace(
            extras={
                "db_object": SimpleNamespace(
                    store=object(),
                    game=object(),
                    format=object(),
                )
            },
            response=SimpleNamespace(send_modal=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
        )
        modal = SimpleNamespace(wait=AsyncMock(), is_submitted=is_submitted)

        with patch(
            "commands.update_commands.UpdatePlayerNamesModal",
            return_value=modal,
        ):
            await UpdateCommands.UpdatePlayerNames.callback(command, interaction)

        return interaction

    async def test_modal_timeout_does_not_report_success(self):
        interaction = await self._run_command(False)

        interaction.followup.send.assert_awaited_once_with(
            "No player names were updated.", ephemeral=True
        )

    async def test_submitted_modal_reports_success(self):
        interaction = await self._run_command(True)

        interaction.followup.send.assert_awaited_once_with(
            "Player names updated!", ephemeral=True
        )


if __name__ == "__main__":
    unittest.main()
