import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, call, patch

from timedposts.automated_updates import (
    BuildWeeklyMetagameChanges,
    UpdateDataGuild,
)
from tuple_conversions import MetagameResult


class BuildWeeklyMetagameChangesTests(unittest.TestCase):
    def test_calculates_percentage_point_changes_and_keeps_new_or_missing_archetypes(self):
        current = [
            MetagameResult("Deck A", 35.0, 55.0),
            MetagameResult("Deck C", 10.0, 45.0),
        ]
        previous = [
            MetagameResult("Deck A", 30.0, 50.0),
            MetagameResult("Deck B", 5.0, 40.0),
        ]

        rows = BuildWeeklyMetagameChanges(current, previous)

        self.assertEqual(
            rows,
            [
                ("Deck A", "35.00", "55.00", "+5.00", "+5.00"),
                ("Deck C", "10.00", "45.00", "+10.00", "N/A"),
                ("Deck B", "0.00", "N/A", "-5.00", "N/A"),
            ],
        )


class UpdateDataGuildTests(unittest.IsolatedAsyncioTestCase):
    async def test_posts_current_metagame_with_changes_from_previous_week(self):
        channel = SimpleNamespace(send=AsyncMock())
        bot = SimpleNamespace(get_channel=lambda channel_id: channel)
        current = [MetagameResult("Deck A", 55.0, 52.0)]
        previous = [MetagameResult("Deck A", 50.0, 48.0)]

        with (
            patch(
                "timedposts.automated_updates.GetDataChannels",
                new=AsyncMock(
                    return_value=[
                        SimpleNamespace(game_id=1, format_id=2, channel_id=3)
                    ]
                ),
            ),
            patch(
                "timedposts.automated_updates.BuildDateRange",
                return_value=(date(2026, 10, 19), date(2026, 12, 14)),
            ),
            patch(
                "timedposts.automated_updates.GetWholeMetagame",
                new=AsyncMock(side_effect=[current, previous]),
            ) as get_metagame,
        ):
            await UpdateDataGuild(bot)

        self.assertEqual(
            get_metagame.await_args_list,
            [
                call(1, 2, date(2026, 10, 19), date(2026, 12, 14), minimum_metagame_percent=0),
                call(1, 2, date(2026, 10, 12), date(2026, 12, 7), minimum_metagame_percent=0),
            ],
        )
        message = channel.send.await_args.args[0]
        self.assertIn("Meta Δ (pp)", message)
        self.assertIn("Win Δ (pp)", message)
        self.assertIn("+5.00", message)
        self.assertIn("+4.00", message)
