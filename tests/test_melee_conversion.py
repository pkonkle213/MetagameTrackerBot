import unittest

from incoming_message_conversions.melee import (
    MeleeJsonPairings,
    MeleePairingsResult,
)


class MeleeConversionTests(unittest.TestCase):
    def test_conversion_returns_named_pairing_error_and_archetype_fields(self):
        result = MeleeJsonPairings(
            [
                {
                    "RoundNumber": 1,
                    "TableNumber": None,
                    "Competitors": [
                        {
                            "Team": {"Players": [{"Name": "Player One"}]},
                            "GameWinsAndGameByes": 2,
                            "Decklists": [{"DecklistName": "Control"}],
                        }
                    ],
                }
            ]
        )

        self.assertIsInstance(result, MeleePairingsResult)
        self.assertEqual(result.pairings[0].player1_name, "Player One")
        self.assertEqual(result.errors, [])
        self.assertEqual(result.archetypes, {"Player One": "Control"})


if __name__ == "__main__":
    unittest.main()
