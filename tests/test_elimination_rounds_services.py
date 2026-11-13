import unittest

from services.elimination_rounds_services import BuildEliminationStandingOutput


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


if __name__ == "__main__":
    unittest.main()
