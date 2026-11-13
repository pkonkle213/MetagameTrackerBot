import unittest
from unittest.mock import AsyncMock

from application.archetype_submission import prepare_archetype_submission


class ArchetypeSubmissionApplicationTests(unittest.IsolatedAsyncioTestCase):
    async def test_imported_archetype_precedes_user_archetype(self):
        validate = AsyncMock()
        importer = AsyncMock(return_value=("Imported Deck", "", True))

        result = await prepare_archetype_submission(
            archetype="User Deck",
            moxfield_link="deck-id",
            validate_candidate=validate,
            import_deck=importer,
        )

        self.assertEqual(result.archetypes, ("Imported Deck", "User Deck"))
        self.assertEqual(validate.await_args_list[0].args, ("User Deck",))
        self.assertEqual(validate.await_args_list[1].args, ("Imported Deck",))
        importer.assert_awaited_once_with("deck-id")

    async def test_import_failure_keeps_user_archetype(self):
        validate = AsyncMock()
        importer = AsyncMock(return_value=("", "Import failed", False))

        result = await prepare_archetype_submission(
            archetype="User Deck",
            moxfield_link="deck-id",
            validate_candidate=validate,
            import_deck=importer,
        )

        self.assertEqual(result.archetypes, ("User Deck",))
        self.assertEqual(result.moxfield_error, "Import failed")

    async def test_import_can_be_submitted_without_user_archetype(self):
        validate = AsyncMock()
        importer = AsyncMock(return_value=("Imported Deck", "", True))

        result = await prepare_archetype_submission(
            archetype="",
            moxfield_link="deck-id",
            validate_candidate=validate,
            import_deck=importer,
        )

        self.assertEqual(result.archetypes, ("Imported Deck",))


if __name__ == "__main__":
    unittest.main()
