import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from input_modals.update_playernames_modal import UpdatePlayerNamesModal


class UpdatePlayerNamesModalTests(unittest.IsolatedAsyncioTestCase):
    async def test_submission_normalizes_names_and_awaits_service(self):
        store = SimpleNamespace(discord_id=10)
        game = SimpleNamespace(id=20)
        format = SimpleNamespace(id=30)
        modal = UpdatePlayerNamesModal(store, game, format)
        modal.old_name = SimpleNamespace(component=SimpleNamespace(value="old"))
        modal.new_name = SimpleNamespace(component=SimpleNamespace(value="new"))
        interaction = Mock()
        interaction.response.defer = AsyncMock()

        with (
            patch(
                "input_modals.update_playernames_modal.ConvertInput",
                side_effect=lambda value: value.strip().title(),
            ),
            patch(
                "input_modals.update_playernames_modal.UpdatePlayerNames",
                new=AsyncMock(),
            ) as update_player_names,
        ):
            await modal.on_submit(interaction)

        interaction.response.defer.assert_awaited_once_with(ephemeral=True)
        update_player_names.assert_awaited_once_with(
            store, game, format, "Old", "New"
        )
        self.assertTrue(modal.is_submitted)


if __name__ == "__main__":
    unittest.main()
