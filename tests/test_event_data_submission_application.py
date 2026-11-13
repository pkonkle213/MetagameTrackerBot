import unittest
from datetime import date
from unittest.mock import AsyncMock

from application.event_data_submission import persist_event_if_new
from custom_errors import KnownError
from tuple_conversions import Event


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


if __name__ == "__main__":
    unittest.main()
