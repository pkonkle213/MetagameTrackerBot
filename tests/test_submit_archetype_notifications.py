import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from services import archetype_notification_service as notifications
from services import event_reporting_progress_presentation_service as progress_presentation
from services import event_reporting_progress_service as progress_service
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
                progress_service,
                "GetEventReportedPercentage",
                new=AsyncMock(return_value=0.76),
            ),
            patch.object(progress_service, "UpdateEvent", new=AsyncMock(return_value=1)) as update,
        ):
            public_output, full_event, updates_counted = (
                await progress_service.CheckEventPercentage(event)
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
                progress_service,
                "GetEventReportedPercentage",
                new=AsyncMock(return_value=None),
            ),
            self.assertRaisesRegex(
                progress_service.KnownError,
                "Unable to get event 1's reported percentage",
            ),
        ):
            await progress_service.CheckEventPercentage(event)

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
                progress_service,
                "GetEventReportedPercentage",
                new=AsyncMock(return_value=0.76),
            ),
            patch.object(
                progress_service, "UpdateEvent", new=AsyncMock(return_value=None)
            ),
            self.assertRaisesRegex(progress_service.KnownError, "Unable to update event 1"),
        ):
            await progress_service.CheckEventPercentage(event)

    async def test_returns_every_chunk_for_a_completed_event(self):
        event = Event(
            1,
            None,
            None,
            2,
            date(2026, 11, 4),
            1,
            1,
            1,
            1,
            "Weekly Event",
            1,
            5,
            None,
            True,
        )
        table = SimpleNamespace(title="Event Details", headers=["Player"], data=[["A"]])

        with (
            patch.object(
                progress_service,
                "GetEventReportedPercentage",
                new=AsyncMock(return_value=1.0),
            ),
            patch.object(progress_service, "UpdateEvent", new=AsyncMock(return_value=1)),
            patch.object(
                progress_presentation, "OneEventDetails", new=AsyncMock(return_value=table)
            ),
            patch.object(
                progress_presentation,
                "BuildTableOutput",
                return_value=["```Event Details chunk 1```", "```Event Details chunk 2```"],
            ),
        ):
            followup, full_event, updates_counted = (
                await progress_service.CheckEventPercentage(event)
            )

        self.assertIn("fully reported", followup)
        self.assertEqual(
            full_event,
            ["```Event Details chunk 1```", "```Event Details chunk 2```"],
        )
        self.assertEqual(updates_counted, 3)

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

        message = notifications.BuildMessage(interaction, event, archetypes)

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
            patch.object(notifications, "BuildMessage", return_value="submission"),
            patch.object(notifications, "MessageStoreFeed", new=AsyncMock()),
            patch.object(
                notifications,
                "CheckEventPercentage",
                new=AsyncMock(return_value=(None, None, 0)),
            ),
            patch.object(
                notifications, "GetFormatMapByEvent", new=AsyncMock(return_value=None)
            ),
        ):
            with self.assertRaisesRegex(notifications.KnownError, "format map for event: 81"):
                await notifications.NotifyArchetypeSubmission(
                    object(), interaction, event, [], None, ""
                )

    async def test_missing_store_feed_uses_fallback_channel(self):
        bot = object()
        event = SimpleNamespace(discord_id=123, game_id=4)
        with (
            patch.object(
                notifications, "GetArchetypeFeed", new=AsyncMock(return_value=None)
            ),
            patch.object(notifications, "MessageChannel", new=AsyncMock()) as send,
        ):
            await notifications.MessageStoreFeed(bot, "message", event)

        send.assert_awaited_once_with(
            bot,
            "message",
            notifications.settings.BOTGUILDID,
            notifications.settings.CLAIMCHANNEL,
        )

    async def test_store_feed_lookup_failure_is_not_misrouted_to_fallback(self):
        bot = object()
        event = SimpleNamespace(discord_id=123, game_id=4)
        with (
            patch.object(
                notifications,
                "GetArchetypeFeed",
                new=AsyncMock(side_effect=RuntimeError("database unavailable")),
            ),
            patch.object(notifications, "MessageChannel", new=AsyncMock()) as send,
            self.assertRaisesRegex(RuntimeError, "database unavailable"),
        ):
            await notifications.MessageStoreFeed(bot, "message", event)

        send.assert_not_awaited()

    async def test_completed_event_sends_every_table_chunk_to_store_and_hubs(self):
        bot = object()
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
            True,
        )
        interaction = SimpleNamespace(
            followup=SimpleNamespace(send=AsyncMock()),
            guild_id=123,
        )
        chunks = ["```Event Details chunk 1```", "```Event Details chunk 2```"]

        with (
            patch.object(notifications, "BuildMessage", return_value="submission"),
            patch.object(notifications, "MessageStoreFeed", new=AsyncMock()),
            patch.object(
                notifications,
                "CheckEventPercentage",
                new=AsyncMock(return_value=(None, chunks, 0)),
            ),
            patch.object(
                notifications,
                "GetFormatMapByEvent",
                new=AsyncMock(return_value=SimpleNamespace(channel_id=789)),
            ),
            patch.object(notifications, "MessageChannel", new=AsyncMock()) as send_channel,
            patch.object(notifications, "MessageHubs", new=AsyncMock()) as send_hubs,
        ):
            await notifications.NotifyArchetypeSubmission(
                bot, interaction, event, [], None, ""
            )

        self.assertEqual(send_channel.await_count, 2)
        self.assertEqual(send_hubs.await_count, 2)
        self.assertEqual(
            [call.args[1] for call in send_channel.await_args_list],
            chunks,
        )
        self.assertEqual(
            [call.args[2] for call in send_hubs.await_args_list],
            [
                "```Weekly Event - Event Details chunk 1```",
                "```Weekly Event - Event Details chunk 2```",
            ],
        )


if __name__ == "__main__":
    unittest.main()
