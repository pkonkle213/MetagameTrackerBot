import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from input_modals.event_selector import EventSelector, GetEvent
from input_modals.submit_archetype_magic_limited_modal import (
    GetEvent as GetLimitedEvent,
)
from input_modals.map_format_modal import MapFormatModal
from input_modals.map_game_modal import GetGame, MapGameModal
from input_modals.submit_event_modal import SetEventInfo


class InputModalErrorTests(unittest.IsolatedAsyncioTestCase):
    async def test_map_game_modal_uses_shared_error_handler(self):
        modal = MapGameModal(
            object(),
            object(),
            [SimpleNamespace(id=1, game_name="Example Game")],
        )
        bot = object()
        interaction = SimpleNamespace(client=bot)
        error = RuntimeError("private database detail")

        with patch(
            "input_modals.map_game_modal.Error", new_callable=AsyncMock
        ) as report_error:
            await modal.on_error(interaction, error)

        report_error.assert_awaited_once_with(bot, interaction, error)
        self.assertFalse(modal.is_submitted)

    async def test_map_format_modal_uses_shared_error_handler(self):
        modal = MapFormatModal(
            object(),
            object(),
            [SimpleNamespace(id=1, format_name="Standard")],
        )
        bot = object()
        interaction = SimpleNamespace(client=bot)
        error = RuntimeError("private database detail")

        with patch(
            "input_modals.map_format_modal.Error", new_callable=AsyncMock
        ) as report_error:
            await modal.on_error(interaction, error)

        report_error.assert_awaited_once_with(bot, interaction, error)

    async def test_event_selector_uses_shared_error_handler(self):
        modal = EventSelector()
        bot = object()
        interaction = SimpleNamespace(client=bot)
        error = RuntimeError("private database detail")

        with patch(
            "input_modals.event_selector.Error", new_callable=AsyncMock
        ) as report_error:
            await modal.on_error(interaction, error)

        report_error.assert_awaited_once_with(bot, interaction, error)
        self.assertFalse(modal.is_submitted)

    def test_game_lookup_rejects_unknown_id_with_known_error(self):
        with self.assertRaisesRegex(KnownError, "Game selected not found"):
            GetGame("2", [SimpleNamespace(id=1)])

    def test_event_lookup_rejects_unknown_id_with_known_error(self):
        with self.assertRaisesRegex(KnownError, "No event found"):
            GetEvent(2, [SimpleNamespace(id=1)])

    def test_limited_event_lookup_rejects_unknown_id_with_known_error(self):
        with self.assertRaisesRegex(KnownError, "No event found"):
            GetLimitedEvent([], "2")

    def test_event_creation_rejects_unknown_continuation_with_known_error(self):
        with self.assertRaisesRegex(KnownError, "Cannot find matching event"):
            SetEventInfo(2, [], "", "", 1, object(), object(), object())


if __name__ == "__main__":
    unittest.main()
