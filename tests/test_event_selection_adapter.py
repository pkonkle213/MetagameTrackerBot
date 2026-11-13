import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

for key, value in {
    "DATABASE_URL": "postgresql://test:test@localhost/test",
    "DISCORD_TOKEN": "test-token",
    "BOT_GUILD_ID": "1",
    "DATA_GUILD_ID": "2",
    "FIVE6_GUILD_ID": "3",
    "BOT_ERROR_ID": "4",
    "BOT_CLAIMSTREAM_ID": "5",
    "BOT_LOG_CHANNELID": "6",
    "BOT_URL_INSTALL": "https://example.com/install",
    "BOT_URL_SOP": "https://example.com/sop",
    "BOT_URL_FEEDBACK": "https://example.com/feedback",
    "PHIL_USERID": "7",
}.items():
    os.environ.setdefault(key, value)

from adapters.discord.event_selection import select_event
from custom_errors import KnownError


class EventSelectionAdapterTests(unittest.IsolatedAsyncioTestCase):
    async def test_returns_submitted_event_after_showing_modal(self):
        event = object()
        modal = SimpleNamespace(
            wait=AsyncMock(return_value=False),
            is_submitted=True,
            event=event,
        )
        interaction = SimpleNamespace(response=SimpleNamespace(send_modal=AsyncMock()))
        store, game, format = object(), object(), object()

        with patch(
            "adapters.discord.event_selection.EventSelector.create",
            new=AsyncMock(return_value=modal),
        ) as create:
            selected = await select_event(
                interaction, store=store, game=game, format=format
            )

        self.assertIs(selected, event)
        create.assert_awaited_once_with(store, game, format)
        interaction.response.send_modal.assert_awaited_once_with(modal)

    async def test_rejects_modal_timeout_or_cancellation(self):
        modal = SimpleNamespace(wait=AsyncMock(), is_submitted=False)
        interaction = SimpleNamespace(response=SimpleNamespace(send_modal=AsyncMock()))

        with (
            patch(
                "adapters.discord.event_selection.EventSelector.create",
                new=AsyncMock(return_value=modal),
            ),
            self.assertRaisesRegex(KnownError, "Modal was not submitted"),
        ):
            await select_event(
                interaction, store=object(), game=object(), format=object()
            )


if __name__ == "__main__":
    unittest.main()
