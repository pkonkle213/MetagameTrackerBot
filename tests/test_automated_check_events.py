import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from timedposts import automated_check_events


class AutomatedEventCheckTests(unittest.IsolatedAsyncioTestCase):
    def make_event(self):
        return SimpleNamespace(
            event_id=42,
            discord_id=101,
            game_id=3,
            format_id=4,
            channel_id=202,
            is_complete=True,
        )

    async def test_last_archetype_message_includes_submission_instructions(self):
        event = self.make_event()
        final_chunk = "x" * 2000
        bot = Mock()

        with (
            patch.object(
                automated_check_events,
                "ThreeDayOldEvents",
                new=AsyncMock(return_value=[event]),
            ),
            patch.object(automated_check_events, "CompleteEvent", new=AsyncMock()),
            patch.object(automated_check_events, "GetToday", return_value=date(2026, 1, 10)),
            patch.object(automated_check_events, "GetDaysAgo", return_value=date(2026, 1, 7)),
            patch.object(
                automated_check_events,
                "GetUnknownArchetypes",
                new=AsyncMock(return_value=[object()]),
            ),
            patch.object(
                automated_check_events,
                "BuildTableOutput",
                return_value=["first chunk", final_chunk],
            ),
            patch.object(
                automated_check_events, "MessageChannel", new=AsyncMock()
            ) as message_channel,
        ):
            await automated_check_events.EventCheck(bot)

        sent_final_message = message_channel.await_args_list[-1].args[1]
        self.assertEqual(len(sent_final_message.split("\nTo submit")[0]), 1940)
        self.assertTrue(sent_final_message.endswith(
            "\nTo submit an archetype, use the command `/submit archetype`"
        ))

    async def test_completed_event_details_use_separate_notification_path(self):
        event = self.make_event()
        event.is_complete = False
        real_event = object()
        table = SimpleNamespace(
            title="Event details",
            headers=["Player", "Wins"],
            data=[("Player One", 3)],
        )
        bot = Mock()

        with (
            patch.object(
                automated_check_events,
                "ThreeDayOldEvents",
                new=AsyncMock(return_value=[event]),
            ),
            patch.object(automated_check_events, "CompleteEvent", new=AsyncMock()),
            patch.object(automated_check_events, "GetToday", return_value=date(2026, 1, 10)),
            patch.object(automated_check_events, "GetDaysAgo", return_value=date(2026, 1, 7)),
            patch.object(
                automated_check_events,
                "GetUnknownArchetypes",
                new=AsyncMock(return_value=[]),
            ),
            patch.object(
                automated_check_events, "GetEvent", new=AsyncMock(return_value=real_event)
            ) as get_event,
            patch.object(
                automated_check_events,
                "OneEventDetails",
                new=AsyncMock(return_value=table),
            ),
            patch.object(
                automated_check_events,
                "BuildTableOutput",
                return_value=["completed event details"],
            ),
            patch.object(
                automated_check_events, "MessageChannel", new=AsyncMock()
            ) as message_channel,
        ):
            await automated_check_events.EventCheck(bot)

        get_event.assert_awaited_once_with(event.event_id)
        message_channel.assert_awaited_once_with(
            bot, "completed event details", event.discord_id, event.channel_id
        )

    async def test_failure_notice_does_not_include_exception_or_all_events(self):
        event = self.make_event()
        bot = Mock()

        with (
            patch.object(
                automated_check_events,
                "ThreeDayOldEvents",
                new=AsyncMock(return_value=[event]),
            ),
            patch.object(
                automated_check_events,
                "CompleteEvent",
                new=AsyncMock(side_effect=RuntimeError("private details")),
            ),
            patch.object(
                automated_check_events, "MessageUser", new=AsyncMock()
            ) as message_user,
            self.assertLogs(automated_check_events.logger, level="ERROR"),
        ):
            await automated_check_events.EventCheck(bot)

        message = message_user.await_args.args[1]
        self.assertIn("event 42", message)
        self.assertIn("Check the bot logs", message)
        self.assertNotIn("private details", message)
        self.assertNotIn("Channel:", message)


if __name__ == "__main__":
    unittest.main()
