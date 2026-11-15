import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from custom_errors import KnownError
from input_modals.submit_event_modal import SubmitEventModal
from services import event_services
from services.event_presentation_service import BuildEventConfirmationMessage
from tuple_conversions import DataInputEnum, GameEnum


class EventConfirmationMessageTests(unittest.TestCase):
    def test_formats_event_type_date_and_selected_input_method(self):
        expected_types = (
            (1, "Weekly"),
            (2, "Tournament"),
            (99, "League"),
        )

        for event_type_id, expected_name in expected_types:
            with self.subTest(event_type_id=event_type_id):
                event = SimpleNamespace(
                    event_type_id=event_type_id,
                    event_name="Weekly Event",
                    event_date=date(2026, 1, 10),
                )

                message = BuildEventConfirmationMessage(event, "Manual")

                self.assertIn("Event Date: 01/10/2026", message)
                self.assertIn(f"Event Type: {expected_name}", message)
                self.assertIn("Data Submission Type: Manual", message)
                self.assertTrue(message.endswith("Is this correct?"))


class EventSelectionServiceTests(unittest.IsolatedAsyncioTestCase):
    def submission_modal(self, game_id):
        return SubmitEventModal(
            SimpleNamespace(discord_id=1),
            SimpleNamespace(id=game_id),
            SimpleNamespace(format_name="standard"),
            [SimpleNamespace(id=1, num_events=0, name="Weekly")],
            [],
        )

    def make_interaction(self):
        return SimpleNamespace(
            response=SimpleNamespace(send_modal=AsyncMock()),
            followup=SimpleNamespace(send=AsyncMock()),
        )

    def modal(self, timed_out):
        modal = Mock()
        modal.submitted_event = SimpleNamespace(
            id=42,
            event_name="Weekly",
            event_date=date(2026, 1, 10),
            event_type_id=1,
        )
        modal.data_submission_type = 1
        modal.data_submission_type_name = DataInputEnum.Manual.name
        modal.wait = AsyncMock(return_value=timed_out)
        return modal

    def test_submission_type_label_comes_from_modal_property(self):
        modal = SubmitEventModal.__new__(SubmitEventModal)

        for submission_type in DataInputEnum:
            with self.subTest(submission_type=submission_type):
                modal.data_submission_type = submission_type.value
                self.assertEqual(
                    modal.data_submission_type_name,
                    submission_type.name,
                )

    def test_magic_defaults_to_manual_submission(self):
        modal = self.submission_modal(GameEnum.Magic.value)
        defaults = [option.label for option in modal.data_types if option.default]

        self.assertEqual(defaults, ["Manual"])

    def test_lorcana_defaults_to_csv_submission(self):
        modal = self.submission_modal(GameEnum.Lorcana.value)
        defaults = [option.label for option in modal.data_types if option.default]

        self.assertEqual(defaults, ["CSV"])

    def test_star_wars_unlimited_defaults_to_melee_submission(self):
        modal = self.submission_modal(GameEnum.StarWarsUnlimited.value)
        defaults = [option.label for option in modal.data_types if option.default]

        self.assertEqual(defaults, ["Melee"])

    def test_one_piece_and_riftbound_have_no_guessed_submission_default(self):
        for game in (GameEnum.OnePiece, GameEnum.Riftbound):
            with self.subTest(game=game):
                modal = self.submission_modal(game.value)
                defaults = [
                    option.label for option in modal.data_types if option.default
                ]

                self.assertEqual(defaults, [])

    async def test_confirmation_uses_modal_submission_type_label(self):
        interaction = self.make_interaction()
        modal = self.modal(False)
        view = Mock()
        view.wait = AsyncMock(return_value=True)
        view.action = None
        view.interaction = None

        with (
            patch.object(
                event_services, "GetEventTypes", new=AsyncMock(return_value=[])
            ),
            patch.object(
                event_services, "GetPreviousEvents", new=AsyncMock(return_value=[])
            ),
            patch.object(event_services, "SubmitEventModal", return_value=modal),
            patch.object(event_services, "ConfirmEvent", return_value=view),
        ):
            with self.assertRaisesRegex(KnownError, "Event confirmation timed out"):
                await event_services.EventForData(
                    interaction, Mock(discord_id=10), Mock(), Mock()
                )

        self.assertIn(
            "Data Submission Type: Manual",
            interaction.followup.send.await_args.args[0],
        )

    async def test_event_modal_timeout_is_reported_as_known_error(self):
        interaction = self.make_interaction()

        with (
            patch.object(
                event_services, "GetEventTypes", new=AsyncMock(return_value=[])
            ),
            patch.object(
                event_services, "GetPreviousEvents", new=AsyncMock(return_value=[])
            ),
            patch.object(
                event_services, "SubmitEventModal", return_value=self.modal(True)
            ),
        ):
            with self.assertRaisesRegex(KnownError, "Event selection timed out"):
                await event_services.EventForData(
                    interaction, Mock(discord_id=10), Mock(), Mock()
                )

    async def test_confirmation_timeout_does_not_return_an_unconfirmed_event(self):
        interaction = self.make_interaction()
        modal = self.modal(False)
        view = Mock()
        view.wait = AsyncMock(return_value=True)
        view.action = None
        view.interaction = None

        with (
            patch.object(
                event_services, "GetEventTypes", new=AsyncMock(return_value=[])
            ),
            patch.object(
                event_services, "GetPreviousEvents", new=AsyncMock(return_value=[])
            ),
            patch.object(event_services, "SubmitEventModal", return_value=modal),
            patch.object(event_services, "ConfirmEvent", return_value=view),
        ):
            with self.assertRaisesRegex(KnownError, "Event confirmation timed out"):
                await event_services.EventForData(
                    interaction, Mock(discord_id=10), Mock(), Mock()
                )


if __name__ == "__main__":
    unittest.main()
