import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from input_modals.submit_archetype_magic_limited_modal import (
    MagicLimitedSubmitArchetypeModal,
)
from input_modals.update_archetype_modal import UpdateArchetypeModal


class ArchetypeModalErrorTests(unittest.IsolatedAsyncioTestCase):
    async def test_update_modal_uses_shared_error_handler(self):
        bot = object()
        modal = UpdateArchetypeModal(
            bot,
            SimpleNamespace(discord_id=1),
            SimpleNamespace(id=2),
            SimpleNamespace(id=3),
        )
        interaction = object()
        error = RuntimeError("private database detail")

        with patch(
            "input_modals.update_archetype_modal.Error", new_callable=AsyncMock
        ) as report_error:
            await modal.on_error(interaction, error)

        report_error.assert_awaited_once_with(bot, interaction, error)

    async def test_magic_limited_modal_uses_shared_error_handler(self):
        bot = object()
        modal = MagicLimitedSubmitArchetypeModal(
            bot,
            None,
            None,
            SimpleNamespace(id=2),
            SimpleNamespace(id=3),
            4,
            [
                SimpleNamespace(
                    id=5,
                    event_date=date(2026, 1, 1),
                    event_name="Example Event",
                )
            ],
            "Player",
        )
        interaction = object()
        error = RuntimeError("private database detail")

        with patch(
            "input_modals.submit_archetype_magic_limited_modal.Error",
            new_callable=AsyncMock,
        ) as report_error:
            await modal.on_error(interaction, error)

        report_error.assert_awaited_once_with(bot, interaction, error)
        self.assertFalse(modal.is_submitted)


if __name__ == "__main__":
    unittest.main()
