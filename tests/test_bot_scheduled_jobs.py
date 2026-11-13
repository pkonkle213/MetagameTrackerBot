import unittest
from unittest.mock import AsyncMock, Mock, patch

import bot_scheduled_jobs


class ScheduledJobErrorTests(unittest.IsolatedAsyncioTestCase):
    async def test_event_check_failure_is_logged_and_reported_safely(self):
        bot = Mock()
        failure = RuntimeError("private database details")

        with (
            patch.object(
                bot_scheduled_jobs,
                "EventCheck",
                new=AsyncMock(side_effect=failure),
            ),
            patch.object(
                bot_scheduled_jobs, "MessageUser", new=AsyncMock()
            ) as message_user,
            self.assertLogs(bot_scheduled_jobs.logger, level="ERROR"),
        ):
            await bot_scheduled_jobs.find_unknown_archetypes.coro(bot)

        message = message_user.await_args.args[1]
        self.assertIn("unknown-archetype check", message)
        self.assertIn("Check the bot logs", message)
        self.assertNotIn("private database details", message)

    async def test_owner_notification_failure_does_not_escape_recurring_job(self):
        bot = Mock()

        with (
            patch.object(
                bot_scheduled_jobs.paid_users,
                "UpdateStores",
                new=AsyncMock(side_effect=RuntimeError("refresh failed")),
            ),
            patch.object(
                bot_scheduled_jobs,
                "MessageUser",
                new=AsyncMock(side_effect=RuntimeError("DM unavailable")),
            ),
            self.assertLogs(bot_scheduled_jobs.logger, level="ERROR"),
        ):
            await bot_scheduled_jobs.sync_paid_entities.coro(bot)


if __name__ == "__main__":
    unittest.main()
