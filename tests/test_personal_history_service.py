import unittest
from types import SimpleNamespace
from unittest.mock import patch

from services.personal_history_service import _BuildPersonalHistoryOutput


class PersonalHistoryServiceTests(unittest.TestCase):
    def test_hub_history_adds_store_column_and_uses_hub_name(self):
        objects = SimpleNamespace(
            hub=SimpleNamespace(hub_name="North Hub"),
            store=None,
        )
        headers = ["Date", "Game", "Archetype"]
        data = [("2026-01-01", "Game", "Control")]

        with patch(
            "services.personal_history_service.BuildTableOutput",
            return_value=["table"],
        ) as build_table:
            result = _BuildPersonalHistoryOutput(objects, headers, data)

        self.assertEqual(result, ["table"])
        build_table.assert_called_once_with(
            "Personal History for North Hub",
            ["Date", "Game", "Store Name", "Archetype"],
            data,
        )

    def test_empty_store_history_returns_the_existing_empty_state(self):
        objects = SimpleNamespace(
            hub=None,
            store=SimpleNamespace(store_name="Local Store"),
        )

        result = _BuildPersonalHistoryOutput(objects, ["Date"], [])

        self.assertEqual(result, ["No history found."])


if __name__ == "__main__":
    unittest.main()
