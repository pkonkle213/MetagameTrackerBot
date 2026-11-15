import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from services import event_selection_service, mass_archetype_workflow
from tuple_conversions import ViewButtonEnum


class EventSelectionServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_selects_event_and_returns_confirmation_interaction(self):
        event = SimpleNamespace(
            event_date=date(2026, 11, 15),
            event_name="Weekly Event",
        )
        selector = SimpleNamespace(
            is_submitted=True,
            event=event,
            wait=AsyncMock(),
        )
        confirmation_interaction = object()
        confirmation = SimpleNamespace(
            action=ViewButtonEnum.Continue.value,
            interaction=confirmation_interaction,
            wait=AsyncMock(),
        )
        interaction = SimpleNamespace(
            response=SimpleNamespace(send_modal=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
        )

        with (
            patch.object(
                event_selection_service.EventSelector,
                "create",
                new=AsyncMock(return_value=selector),
            ) as create_selector,
            patch.object(event_selection_service, "ConfirmEvent", return_value=confirmation),
        ):
            result = await event_selection_service.SelectEvent(
                interaction, object(), object(), object()
            )

        self.assertEqual(result, (event, confirmation_interaction))
        create_selector.assert_awaited_once()
        interaction.response.send_modal.assert_awaited_once_with(selector)
        interaction.followup.send.assert_awaited_once()
        self.assertIs(
            mass_archetype_workflow.SelectEvent,
            event_selection_service.SelectEvent,
        )

    async def test_cancel_returns_no_event(self):
        event = SimpleNamespace(
            event_date=date(2026, 11, 15),
            event_name="Weekly Event",
        )
        selector = SimpleNamespace(is_submitted=True, event=event, wait=AsyncMock())
        confirmation = SimpleNamespace(
            action=ViewButtonEnum.Cancel.value,
            interaction=None,
            wait=AsyncMock(),
        )
        interaction = SimpleNamespace(
            response=SimpleNamespace(send_modal=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
        )

        with (
            patch.object(
                event_selection_service.EventSelector,
                "create",
                new=AsyncMock(return_value=selector),
            ),
            patch.object(event_selection_service, "ConfirmEvent", return_value=confirmation),
        ):
            result = await event_selection_service.SelectEvent(
                interaction, object(), object(), object()
            )

        self.assertEqual(result, (None, None))

    async def test_unsubmitted_selector_raises_known_error(self):
        selector = SimpleNamespace(is_submitted=False, wait=AsyncMock())
        interaction = SimpleNamespace(
            response=SimpleNamespace(send_modal=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
        )

        with (
            patch.object(
                event_selection_service.EventSelector,
                "create",
                new=AsyncMock(return_value=selector),
            ),
            self.assertRaisesRegex(KnownError, "Event selection was not submitted"),
        ):
            await event_selection_service.SelectEvent(
                interaction, object(), object(), object()
            )

    async def test_confirmation_without_action_raises_timeout_error(self):
        event = SimpleNamespace(
            event_date=date(2026, 11, 15),
            event_name="Weekly Event",
        )
        selector = SimpleNamespace(is_submitted=True, event=event, wait=AsyncMock())
        confirmation = SimpleNamespace(
            action=None,
            interaction=None,
            wait=AsyncMock(),
        )
        interaction = SimpleNamespace(
            response=SimpleNamespace(send_modal=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
        )

        with (
            patch.object(
                event_selection_service.EventSelector,
                "create",
                new=AsyncMock(return_value=selector),
            ),
            patch.object(event_selection_service, "ConfirmEvent", return_value=confirmation),
            self.assertRaisesRegex(KnownError, "confirmation timed out"),
        ):
            await event_selection_service.SelectEvent(
                interaction, object(), object(), object()
            )
