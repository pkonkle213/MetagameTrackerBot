import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from commands.metagame_command import MetagameCommand


class MetagameCommandTests(unittest.IsolatedAsyncioTestCase):
    async def _run_command(self, objects, guild_id=123, metagame_label=None):
        interaction = SimpleNamespace(
            response=SimpleNamespace(defer=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
            extras={"db_object": objects},
            guild_id=guild_id,
            channel_id=456,
        )
        command = MetagameCommand(object())

        with (
            patch("commands.metagame_command.DATAGUILDID", -1),
            patch(
                "services.date_functions.GetToday",
                return_value=date(2026, 6, 1),
            ),
            patch(
                "commands.metagame_command.BuildDateRange",
                return_value=(date(2026, 1, 2), date(2026, 3, 4)),
            ),
            patch(
                "commands.metagame_command.GetMetagameForContext",
                new=AsyncMock(
                    return_value=(
                        [object()],
                        metagame_label or objects.format.format_name.title(),
                    )
                ),
            ),
            patch(
                "commands.metagame_command.BuildTableOutput",
                return_value=["table"],
            ) as build_table,
        ):
            await MetagameCommand.ViewMetagame.callback(command, interaction)

        return interaction, build_table

    async def test_store_title_uses_shared_date_format(self):
        objects = SimpleNamespace(
            game=object(),
            format=SimpleNamespace(format_name="standard"),
            store=object(),
            hub=None,
            region=None,
        )

        _, build_table = await self._run_command(objects)

        self.assertEqual(
            build_table.call_args.args[0],
            "Standard metagame from 01/02 to 03/04",
        )

    async def test_hub_region_title_uses_shared_date_format(self):
        objects = SimpleNamespace(
            game=object(),
            format=SimpleNamespace(format_name="standard"),
            store=None,
            hub=SimpleNamespace(region_id=None),
            region=SimpleNamespace(region_name="west"),
        )

        _, build_table = await self._run_command(objects, metagame_label="West")

        self.assertEqual(
            build_table.call_args.args[0],
            "West metagame from 01/02 to 03/04",
        )


if __name__ == "__main__":
    unittest.main()
