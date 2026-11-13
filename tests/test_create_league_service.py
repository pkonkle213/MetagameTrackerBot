import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from services.league_services import CreateLeague


class CreateLeagueServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_store_only_context_uses_store_modal(self):
        bot = object()
        store = SimpleNamespace(discord_id=20)
        game = SimpleNamespace(id=30)
        format = SimpleNamespace(id=40)
        modal = SimpleNamespace(wait=AsyncMock())
        objects = SimpleNamespace(
            store=store,
            hub=None,
            game=game,
            format=format,
        )
        interaction = SimpleNamespace(
            response=SimpleNamespace(send_modal=AsyncMock())
        )

        with (
            patch(
                "services.league_services.HubLeagueInputModal.create",
                new=AsyncMock(),
            ) as create_hub_modal,
            patch(
                "services.league_services.LeagueInputModal",
                return_value=modal,
            ) as create_store_modal,
        ):
            await CreateLeague(bot, interaction, objects)

        create_store_modal.assert_called_once_with(bot, store, game, format)
        create_hub_modal.assert_not_awaited()
        interaction.response.send_modal.assert_awaited_once_with(modal)
        modal.wait.assert_awaited_once()

    async def test_hub_context_uses_hub_modal_without_constructing_store_modal(self):
        bot = object()
        hub = SimpleNamespace(discord_id=10)
        store = SimpleNamespace(discord_id=20)
        game = SimpleNamespace(id=30)
        format = SimpleNamespace(id=40)
        modal = SimpleNamespace(wait=AsyncMock())
        objects = SimpleNamespace(store=store, hub=hub, game=game, format=format)
        interaction = SimpleNamespace(
            extras={"db_object": objects},
            response=SimpleNamespace(send_modal=AsyncMock()),
        )

        with (
            patch(
                "services.league_services.HubLeagueInputModal.create",
                new=AsyncMock(return_value=modal),
            ) as create_hub_modal,
            patch("services.league_services.LeagueInputModal") as create_store_modal,
        ):
            await CreateLeague(bot, interaction, objects)

        create_hub_modal.assert_awaited_once_with(bot, hub, game, format)
        create_store_modal.assert_not_called()
        interaction.response.send_modal.assert_awaited_once_with(modal)
        modal.wait.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
