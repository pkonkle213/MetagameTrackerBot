import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from input_modals.hub_league_input_modal import HubLeagueInputModal
from input_modals.league_input_modal import LeagueInputModal


class LeagueModalErrorTests(unittest.IsolatedAsyncioTestCase):
    async def test_store_modal_uses_shared_error_handler(self):
        bot = object()
        modal = LeagueInputModal(
            bot,
            SimpleNamespace(discord_id=1),
            SimpleNamespace(id=2),
            SimpleNamespace(id=3),
        )
        interaction = object()
        error = RuntimeError("private database detail")

        with patch(
            "input_modals.league_input_modal.Error", new_callable=AsyncMock
        ) as report_error:
            await modal.on_error(interaction, error)

        report_error.assert_awaited_once_with(bot, interaction, error)
        self.assertFalse(modal.is_submitted)

    async def test_hub_modal_uses_shared_error_handler(self):
        bot = object()
        modal = HubLeagueInputModal(
            bot,
            SimpleNamespace(discord_id=1),
            SimpleNamespace(id=2),
            SimpleNamespace(id=3),
            allowed_stores=[
                SimpleNamespace(discord_id=4, store_name="Example Store")
            ],
        )
        interaction = object()
        error = RuntimeError("private database detail")

        with patch(
            "input_modals.hub_league_input_modal.Error", new_callable=AsyncMock
        ) as report_error:
            await modal.on_error(interaction, error)

        report_error.assert_awaited_once_with(bot, interaction, error)
        self.assertFalse(modal.is_submitted)


if __name__ == "__main__":
    unittest.main()
