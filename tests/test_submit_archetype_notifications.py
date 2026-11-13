import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from services import submit_archetype_service as service
from tuple_conversions import Event, PlayerArchetype


class CheckEventPercentageTests(unittest.IsolatedAsyncioTestCase):
    async def test_catches_up_all_milestones_reached_by_a_batch(self):
        event = Event(
            1,
            None,
            None,
            2,
            date(2026, 11, 4),
            1,
            1,
            0,
            1,
            "Weekly Event",
            1,
            5,
            None,
            False,
        )

        with (
            patch.object(
                service,
                "GetEventReportedPercentage",
                new=AsyncMock(return_value=0.76),
            ),
            patch.object(service, "UpdateEvent", new=AsyncMock(return_value=1)) as update,
        ):
            public_output, full_event, updates_counted = (
                await service.CheckEventPercentage(event)
            )

        self.assertEqual(updates_counted, 3)
        self.assertEqual(update.await_count, 3)
        self.assertIn("76% reported", public_output)
        self.assertIsNone(full_event)

    async def test_missing_percentage_raises_known_error_in_service(self):
        event = Event(
            1,
            None,
            None,
            2,
            date(2026, 11, 4),
            1,
            1,
            0,
            1,
            "Weekly Event",
            1,
            5,
            None,
            False,
        )

        with (
            patch.object(
                service,
                "GetEventReportedPercentage",
                new=AsyncMock(return_value=None),
            ),
            self.assertRaisesRegex(
                service.KnownError,
                "Unable to get event 1's reported percentage",
            ),
        ):
            await service.CheckEventPercentage(event)

    async def test_missing_event_update_raises_known_error_in_service(self):
        event = Event(
            1,
            None,
            None,
            2,
            date(2026, 11, 4),
            1,
            1,
            0,
            1,
            "Weekly Event",
            1,
            5,
            None,
            False,
        )

        with (
            patch.object(
                service,
                "GetEventReportedPercentage",
                new=AsyncMock(return_value=0.76),
            ),
            patch.object(
                service, "UpdateEvent", new=AsyncMock(return_value=None)
            ),
            self.assertRaisesRegex(service.KnownError, "Unable to update event 1"),
        ):
            await service.CheckEventPercentage(event)

    def test_build_message_includes_every_submitted_archetype(self):
        interaction = SimpleNamespace(
            user=SimpleNamespace(display_name="Submitter", id=123),
            guild=SimpleNamespace(name="Example Server", id=456),
        )
        event = SimpleNamespace(event_name="Weekly Event")
        archetypes = [
            PlayerArchetype("Player One", "Deck One"),
            PlayerArchetype("Player Two", "Deck Two"),
        ]

        message = service.BuildMessage(interaction, event, archetypes)

        self.assertIn("Archetype submitted: Deck One", message)
        self.assertIn("For player name: Player One", message)
        self.assertIn("Archetype submitted: Deck Two", message)
        self.assertIn("For player name: Player Two", message)


class ArchetypeNotificationRoutingTests(unittest.IsolatedAsyncioTestCase):
    async def test_missing_format_map_becomes_service_error(self):
        interaction = SimpleNamespace(
            followup=SimpleNamespace(send=AsyncMock()),
            guild_id=123,
        )
        event = SimpleNamespace(id=81, event_name="Weekly Event")

        with (
            patch.object(service, "BuildMessage", return_value="submission"),
            patch.object(service, "MessageStoreFeed", new=AsyncMock()),
            patch.object(
                service,
                "CheckEventPercentage",
                new=AsyncMock(return_value=(None, None, 0)),
            ),
            patch.object(
                service, "GetFormatMapByEvent", new=AsyncMock(return_value=None)
            ),
        ):
            with self.assertRaisesRegex(service.KnownError, "format map for event: 81"):
                await service.NotifyArchetypeSubmission(
                    object(), interaction, event, [], None, ""
                )

    async def test_missing_store_feed_uses_fallback_channel(self):
        bot = object()
        event = SimpleNamespace(discord_id=123, game_id=4)
        with (
            patch.object(
                service, "GetArchetypeFeed", new=AsyncMock(return_value=None)
            ),
            patch.object(service, "MessageChannel", new=AsyncMock()) as send,
        ):
            await service.MessageStoreFeed(bot, "message", event)

        send.assert_awaited_once_with(
            bot,
            "message",
            service.settings.BOTGUILDID,
            service.settings.CLAIMCHANNEL,
        )

    async def test_store_feed_lookup_failure_is_not_misrouted_to_fallback(self):
        bot = object()
        event = SimpleNamespace(discord_id=123, game_id=4)
        with (
            patch.object(
                service,
                "GetArchetypeFeed",
                new=AsyncMock(side_effect=RuntimeError("database unavailable")),
            ),
            patch.object(service, "MessageChannel", new=AsyncMock()) as send,
            self.assertRaisesRegex(RuntimeError, "database unavailable"),
        ):
            await service.MessageStoreFeed(bot, "message", event)

        send.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
