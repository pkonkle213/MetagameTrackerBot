import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from input_modals.hub_league_input_modal import HubLeagueInputModal
from input_modals.league_input_modal import LeagueInputModal


def make_interaction():
    return SimpleNamespace(
        user=SimpleNamespace(id=123),
        guild_id=456,
        channel_id=789,
        response=SimpleNamespace(send_message=AsyncMock()),
    )


def make_league():
    return SimpleNamespace(
        id=12,
        name="Weekly League",
        start_date=date(2026, 1, 1),
        end_date=date(2026, 12, 31),
        top_cut=8,
        description="",
    )


def set_field_value(modal, field_name, value):
    setattr(
        modal,
        field_name,
        SimpleNamespace(component=SimpleNamespace(value=value)),
    )


class LeagueModalSubmissionTests(unittest.IsolatedAsyncioTestCase):
    async def test_store_league_modal_marks_successful_submission(self):
        modal = LeagueInputModal(
            object(),
            SimpleNamespace(discord_id=1),
            SimpleNamespace(id=2),
            SimpleNamespace(id=3),
        )
        set_field_value(modal, "league_name", "Weekly League")
        set_field_value(modal, "start_date", "01/01/2026")
        set_field_value(modal, "end_date", "12/31/2026")
        set_field_value(modal, "top_cut", "8")
        set_field_value(modal, "description", "")

        with (
            patch(
                "input_modals.league_input_modal.CreateLeagueInput",
                new=AsyncMock(return_value=make_league()),
            ),
            patch(
                "input_modals.league_input_modal.MessageChannel",
                new=AsyncMock(),
            ),
        ):
            await modal.on_submit(make_interaction())

        self.assertTrue(modal.is_submitted)

    async def test_hub_league_modal_marks_successful_submission(self):
        modal = HubLeagueInputModal(
            object(),
            SimpleNamespace(discord_id=1),
            SimpleNamespace(id=2),
            SimpleNamespace(id=3),
            allowed_stores=[
                SimpleNamespace(discord_id=4, store_name="Example Store")
            ],
        )
        set_field_value(modal, "league_name", "Weekly League")
        set_field_value(modal, "date_range", "01/01/2026 - 12/31/2026")
        set_field_value(modal, "top_cut", "8")
        set_field_value(modal, "description", "")
        modal.associated_stores = SimpleNamespace(
            component=SimpleNamespace(values=[])
        )

        with (
            patch(
                "input_modals.hub_league_input_modal.CreateLeagueInput",
                new=AsyncMock(return_value=make_league()),
            ),
            patch(
                "input_modals.hub_league_input_modal.SaveAssociatedStores",
                new=AsyncMock(),
            ),
            patch(
                "input_modals.hub_league_input_modal.MessageChannel",
                new=AsyncMock(),
            ),
        ):
            await modal.on_submit(make_interaction())

        self.assertTrue(modal.is_submitted)


if __name__ == "__main__":
    unittest.main()
