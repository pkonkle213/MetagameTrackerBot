import unittest

from application.decklist_presentation import build_decklist_presentations
from tuple_conversions import Card, Deck


class DecklistPresentationTests(unittest.TestCase):
    def test_formats_boards_links_and_results_without_discord_objects(self):
        decks = [
            Deck(1, "Control", 3, 1, 0, " https://moxfield.com/decks/one "),
            Deck(2, "Aggro", 2, 2, 0, None),
        ]
        cards = [
            Card(1, 2, "Island", True),
            Card(1, 1, "Counterspell", False),
            Card(2, 4, "Mountain", True),
        ]

        result = build_decklist_presentations(decks, cards)

        self.assertEqual(len(result), 2)
        self.assertEqual(result[0].title, "Control (3 - 1 - 0)")
        self.assertEqual(
            result[0].description,
            "Mainboard\n---------\n2 Island\n\nSideboard\n---------\n1 Counterspell",
        )
        self.assertEqual(result[0].link, "https://moxfield.com/decks/one")
        self.assertIn("4 Mountain", result[1].description)
        self.assertEqual(result[1].link, "No link")


if __name__ == "__main__":
    unittest.main()
