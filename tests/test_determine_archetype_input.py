import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from services import determine_archetype_input as service
from tuple_conversions import GameEnum


class ArchetypeModalSelectionTests(unittest.TestCase):
    def test_magic_limited_uses_limited_modal(self):
        bot = object()
        events = [object()]
        store, hub = object(), object()
        game = SimpleNamespace(id=GameEnum.Magic.value)
        format = SimpleNamespace(is_limited=True)
        modal = object()

        with (
            patch.object(
                service, "MagicLimitedSubmitArchetypeModal", return_value=modal
            ) as limited_modal,
            patch.object(service, "LorcanaSubmitArchetypeModal") as lorcana_modal,
            patch.object(service, "SubmitArchetypeModal") as general_modal,
        ):
            result = service._build_archetype_modal(
                bot, 42, events, store, hub, game, format, "Player", ["Deck"], True
            )

        self.assertIs(result, modal)
        limited_modal.assert_called_once_with(
            bot, store, hub, game, format, 42, events, "Player", True
        )
        lorcana_modal.assert_not_called()
        general_modal.assert_not_called()

    def test_lorcana_uses_its_game_specific_modal(self):
        game = SimpleNamespace(id=GameEnum.Lorcana.value)
        format = SimpleNamespace(is_limited=False)
        modal = object()

        with (
            patch.object(service, "MagicLimitedSubmitArchetypeModal") as limited_modal,
            patch.object(
                service, "LorcanaSubmitArchetypeModal", return_value=modal
            ) as lorcana_modal,
            patch.object(service, "SubmitArchetypeModal") as general_modal,
        ):
            result = service._build_archetype_modal(
                object(), 42, [], None, None, game, format, "Player", ["Deck"], False
            )

        self.assertIs(result, modal)
        lorcana_modal.assert_called_once()
        limited_modal.assert_not_called()
        general_modal.assert_not_called()

    def test_other_games_use_general_modal(self):
        game = SimpleNamespace(id=GameEnum.OnePiece.value)
        format = SimpleNamespace(is_limited=False)
        modal = object()

        with (
            patch.object(service, "MagicLimitedSubmitArchetypeModal") as limited_modal,
            patch.object(service, "LorcanaSubmitArchetypeModal") as lorcana_modal,
            patch.object(
                service, "SubmitArchetypeModal", return_value=modal
            ) as general_modal,
        ):
            result = service._build_archetype_modal(
                object(), 42, [], None, None, game, format, "Player", ["Deck"], True
            )

        self.assertIs(result, modal)
        general_modal.assert_called_once()
        limited_modal.assert_not_called()
        lorcana_modal.assert_not_called()


class ArchetypeModalInteractionTests(unittest.IsolatedAsyncioTestCase):
    async def test_sends_selected_modal_and_waits_for_submission(self):
        modal = Mock()
        modal.wait = AsyncMock()
        interaction = Mock()
        interaction.response.send_modal = AsyncMock()

        with patch.object(service, "_build_archetype_modal", return_value=modal):
            await service.GetArchetypeModal(
                object(),
                42,
                [],
                interaction,
                None,
                None,
                SimpleNamespace(id=GameEnum.OnePiece.value),
                SimpleNamespace(is_limited=False),
                "Player",
                [],
                True,
            )

        interaction.response.send_modal.assert_awaited_once_with(modal)
        modal.wait.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
