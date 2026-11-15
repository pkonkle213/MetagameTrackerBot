import unittest
from datetime import date
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from custom_errors import KnownError
from services.elimination_rounds_presentation_service import (
    BuildEliminationPairingOutput,
    BuildEliminationStandingOutput,
)
from services import elimination_rounds_services
from tuple_conversions import ReportedAsEnum


class EliminationRoundPresentationTests(unittest.TestCase):
    def test_standings_output_includes_all_top_eight_sections(self):
        data = [(f"Archetype {place}", 3, 0, 0) for place in range(1, 9)]

        output = BuildEliminationStandingOutput(data)

        self.assertEqual(
            output,
            "Winner:\n"
            "  Archetype 1\n\n"
            "Runner Up:\n"
            "  Archetype 2\n\n"
            "Semifinalists:\n"
            "  Archetype 3\n"
            "  Archetype 4\n\n"
            "Quarterfinalists:\n"
            "  Archetype 5\n"
            "  Archetype 6\n"
            "  Archetype 7\n"
            "  Archetype 8",
        )

    def test_four_standings_omit_quarterfinalists(self):
        output = BuildEliminationStandingOutput(
            [(f"Archetype {place}", 3, 0, 0) for place in range(1, 5)]
        )

        self.assertIn("Semifinalists:", output)
        self.assertNotIn("Quarterfinalists:", output)

    def test_empty_standings_return_empty_output(self):
        self.assertEqual(BuildEliminationStandingOutput([]), "")

    def test_standing_sections_match_every_available_result_count(self):
        for count in range(1, 9):
            with self.subTest(count=count):
                data = [(f"Player {place}", 3, 0, 0) for place in range(1, count + 1)]
                output = BuildEliminationStandingOutput(data)

                self.assertIn("Winner:\n  Player 1", output)
                self.assertEqual("Runner Up:" in output, count >= 2)
                self.assertEqual("Semifinalists:" in output, count >= 3)
                self.assertEqual("Quarterfinalists:" in output, count >= 5)

    def test_pairing_outcomes_use_each_match_score_independently(self):
        data = [
            (6, "Finalist A", 2, "Finalist B", 1),
            (5, "Semi A", 0, "Semi B", 2),
            (5, "Semi C", 1, "Semi D", 1),
            (4, "Quarter A", 1, "Quarter B", 1),
            (4, "Quarter C", 2, "Quarter D", 0),
            (4, "Quarter E", 0, "Quarter F", 2),
            (4, "Quarter G", 2, "Quarter H", 1),
        ]

        output = BuildEliminationPairingOutput(data)

        self.assertIn("Finalist A defeated Finalist B", output)
        self.assertIn("Semi B defeated Semi A", output)
        self.assertIn("Semi C drew with Semi D", output)
        self.assertIn("Quarter A drew with Quarter B", output)
        self.assertNotIn("Finalist A drew with Finalist B", output)

    def test_pairing_formatter_rejects_unsupported_bracket_size(self):
        with self.assertRaisesRegex(KnownError, "top-four pairing bracket"):
            BuildEliminationPairingOutput([(1, "Player A", 1, "Player B", 0)])

    def test_top_four_uses_final_match_score_not_semifinal_draws(self):
        data = [
            (3, "Finalist A", 2, "Finalist B", 1),
            (2, "Semi A", 1, "Semi B", 1),
            (2, "Semi C", 2, "Semi D", 1),
        ]

        output = BuildEliminationPairingOutput(data)

        self.assertIn("Finalist A defeated Finalist B", output)
        self.assertIn("Semi A drew with Semi B", output)
        self.assertIn("Semi C defeated Semi D", output)

    def test_top_eight_rejects_five_match_bracket(self):
        data = [
            (round_number, f"Player {index}", 1, f"Opponent {index}", 0)
            for index, round_number in enumerate((6, 5, 5, 4, 4))
        ]

        with self.assertRaisesRegex(KnownError, "top-eight pairing bracket"):
            BuildEliminationPairingOutput(data)


class EliminationRoundServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_standings_are_formatted_after_loading(self):
        event = SimpleNamespace(
            event_date=date(2026, 3, 8),
            event_name="City Open",
            reported_as=ReportedAsEnum.Standings.value,
        )
        standings = [("Winner", 3, 0, 0)]

        with patch.object(
            elimination_rounds_services,
            "GetEliminationStandings",
            new=AsyncMock(return_value=standings),
        ) as get_standings:
            output = await elimination_rounds_services.GetEliminationRoundData(event)

        get_standings.assert_awaited_once_with(event)
        self.assertEqual(output, "```03/08/2026 - City Open's Top 8:\nWinner:\n  Winner```")


if __name__ == "__main__":
    unittest.main()
