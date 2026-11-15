import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from data.commands_data import CommandAccessContext
from output_builder import BuildTableOutput
from services.commands_presentation_service import BuildCommandsHereOutput
from services.commands_services import GetCommandsUser


class CommandsServiceTests(unittest.IsolatedAsyncioTestCase):
    def test_here_commands_presentation_uses_requirement_column(self):
        output = BuildCommandsHereOutput([("/submit data", "Submitter")])

        self.assertEqual(
            output,
            BuildTableOutput(
                "Commands in this channel",
                ["Name", "Requirement"],
                [("/submit data", "Submitter")],
            ),
        )

    async def test_for_me_uses_table_layout_with_personalized_command_rows(self):
        objects = SimpleNamespace(
            store=None,
            hub=None,
            game=None,
            format=None,
            region=None,
        )
        guild = SimpleNamespace(id=42, roles=[])
        user = SimpleNamespace(id=7, roles=[])
        rows = [
            ("/submit data", "Submit an event's data"),
            ("/commands all", ""),
        ]

        with (
            patch(
                "services.commands_services.GetUserCommands",
                new_callable=AsyncMock,
                return_value=rows,
            ) as get_user_commands,
            patch("services.commands_services.isMTSubmitter", return_value=False),
            patch("services.commands_services.isMTStore", return_value=False),
            patch("services.commands_services.apu.IsPaidUser", return_value=False),
            patch("services.commands_services.apu.IsPaidStore", return_value=False),
            patch("services.commands_services.apu.IsPaidHub", return_value=False),
        ):
            output = await GetCommandsUser(objects, guild, user)

        self.assertEqual(
            output,
            BuildTableOutput(
                "Commands available to you",
                ["Name", "Description"],
                [
                    ("/submit data", "Submit an event's data"),
                    ("/commands all", "No description"),
                ],
            ),
        )
        self.assertIn("/submit data", "\n".join(output))
        self.assertIn("Submit an event's data", "\n".join(output))
        self.assertIn("No description", "\n".join(output))
        get_user_commands.assert_awaited_once_with(
            CommandAccessContext(
                is_store=False,
                is_hub=False,
                has_game=False,
                has_format=False,
                user_is_submitter=False,
                user_is_store=False,
                user_is_paid=False,
                store_is_paid=False,
                hub_is_paid=False,
            )
        )

    async def test_empty_results_raise_known_error_in_service_layer(self):
        objects = SimpleNamespace(
            store=None,
            hub=None,
            game=None,
            format=None,
            region=None,
        )
        guild = SimpleNamespace(id=42, roles=[])
        user = SimpleNamespace(id=7, roles=[])

        with (
            patch(
                "services.commands_services.GetUserCommands",
                new_callable=AsyncMock,
                return_value=[],
            ),
            patch("services.commands_services.isMTSubmitter", return_value=False),
            patch("services.commands_services.isMTStore", return_value=False),
            patch("services.commands_services.apu.IsPaidUser", return_value=False),
            patch("services.commands_services.apu.IsPaidStore", return_value=False),
            patch("services.commands_services.apu.IsPaidHub", return_value=False),
            self.assertRaisesRegex(KnownError, "No commands found for this channel"),
        ):
            await GetCommandsUser(objects, guild, user)


if __name__ == "__main__":
    unittest.main()
