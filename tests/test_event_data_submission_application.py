import unittest
from datetime import date
from unittest.mock import AsyncMock

from application.event_data_submission import persist_event_if_new
from custom_errors import KnownError
from tuple_conversions import DataConverted, Event, Pairing, Standing


class EventDataSubmissionApplicationTests(unittest.IsolatedAsyncioTestCase):
    def make_event(self, event_id=0):
        return Event(
            event_id,
            None,
            None,
            1234,
            date(2026, 11, 13),
            1,
            2,
            0,
            1,
            "Weekly Tournament",
            1,
            10,
            None,
            False,
        )

    async def test_new_event_is_persisted_and_returned_with_database_id(self):
        event = self.make_event()
        create_event = AsyncMock(return_value=42)

        persisted = await persist_event_if_new(
            event,
            is_new_event=True,
            submitter_id=88,
            create_event=create_event,
        )

        create_event.assert_awaited_once_with(event, 88)
        self.assertEqual(persisted.id, 42)
        self.assertEqual(persisted.event_name, event.event_name)

    async def test_existing_event_is_not_created_again(self):
        event = self.make_event(event_id=17)
        create_event = AsyncMock()

        persisted = await persist_event_if_new(
            event,
            is_new_event=False,
            submitter_id=88,
            create_event=create_event,
        )

        create_event.assert_not_awaited()
        self.assertIs(persisted, event)

    async def test_missing_insert_result_becomes_user_facing_error(self):
        with self.assertRaisesRegex(KnownError, "Unable to create event"):
            await persist_event_if_new(
                self.make_event(),
                is_new_event=True,
                submitter_id=88,
                create_event=AsyncMock(return_value=None),
            )

    async def test_submission_updates_event_details_before_saving_results(self):
        from application.event_data_submission import save_submission_results

        event = self.make_event(event_id=17)
        pairing = Pairing(1, "Alice", 2, 1, "Bob")
        data = DataConverted(
            [pairing],
            None,
            None,
            None,
            321,
            event_name="Updated Event",
            event_date=date(2026, 10, 18),
        )
        update_details = AsyncMock(return_value=True)
        add_pairings = AsyncMock(return_value=[])

        saved = await save_submission_results(
            event,
            data,
            88,
            update_event_details=update_details,
            add_standing_results=AsyncMock(),
            add_pairing_results=add_pairings,
            replace_pairing_results=AsyncMock(),
        )

        update_details.assert_awaited_once_with(
            17, "Updated Event", date(2026, 10, 18), 321
        )
        add_pairings.assert_awaited_once_with(saved, [pairing], 88)
        self.assertEqual(saved.event_name, "Updated Event")
        self.assertEqual(saved.event_date, date(2026, 10, 18))
        self.assertEqual(saved.custom_event_id, 321)

    async def test_submission_routes_standings_and_replacement_pairings(self):
        from application.event_data_submission import save_submission_results

        event = self.make_event(event_id=17)
        standing = Standing("Alice", 3, 1, 0)
        pairing = Pairing(1, "Alice", 2, 1, "Bob")
        add_standings = AsyncMock(return_value=[])
        add_pairings = AsyncMock(return_value=[])
        replace_pairings = AsyncMock()

        await save_submission_results(
            event,
            DataConverted(None, [standing], None, None, None),
            88,
            update_event_details=AsyncMock(),
            add_standing_results=add_standings,
            add_pairing_results=add_pairings,
            replace_pairing_results=replace_pairings,
        )
        await save_submission_results(
            event,
            DataConverted([pairing], None, None, None, None, replace_pairings=True),
            88,
            update_event_details=AsyncMock(),
            add_standing_results=AsyncMock(),
            add_pairing_results=add_pairings,
            replace_pairing_results=replace_pairings,
        )

        add_standings.assert_awaited_once_with(event, [standing], 88)
        add_pairings.assert_not_awaited()
        replace_pairings.assert_awaited_once_with(event, [pairing], 88)

    async def test_submission_does_not_save_results_when_detail_update_fails(self):
        from application.event_data_submission import save_submission_results

        event = self.make_event(event_id=17)
        update_details = AsyncMock(return_value=False)
        add_pairings = AsyncMock()

        with self.assertRaisesRegex(KnownError, "Unable to update event details"):
            await save_submission_results(
                event,
                DataConverted(
                    None,
                    None,
                    None,
                    None,
                    321,
                    event_name="Updated Event",
                    event_date=date(2026, 10, 18),
                ),
                88,
                update_event_details=update_details,
                add_standing_results=AsyncMock(),
                add_pairing_results=add_pairings,
                replace_pairing_results=AsyncMock(),
            )

        add_pairings.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
