import unittest

from services import personal_matchups_presentation_service as presentation
from services import personal_matchups_services as service
from tuple_conversions import PersonalMatchupRows


class PersonalMatchupsPresentationTests(unittest.TestCase):
    def test_groups_rows_by_player_archetype_and_builds_embeds(self):
        rows = [
            PersonalMatchupRows("Control", 1, "Aggro", 1, 2, 50.0),
            PersonalMatchupRows("Control", 1, "Combo", 2, 4, 75.0),
            PersonalMatchupRows("Aggro", 2, "Control", 1, 1, 0.0),
        ]

        archetypes = presentation.BuildPersonalMatchups(rows)
        embeds = presentation.BuildMatchupsOutput(archetypes)

        self.assertEqual(
            [archetype.archetype for archetype in archetypes],
            ["Control", "Aggro"],
        )
        self.assertEqual(
            [embed.title for embed in embeds],
            ["Control - Win Percentages", "Aggro - Win Percentages"],
        )
        self.assertEqual(
            embeds[0].description,
            "Aggro - 50.0% (2 matches)\nCombo - 75.0% (4 matches)",
        )
        self.assertEqual(embeds[1].description, "Control - 0.0% (1 match)")

    def test_service_keeps_legacy_presentation_exports(self):
        self.assertIs(service.BuildPersonalMatchups, presentation.BuildPersonalMatchups)
        self.assertIs(service.BuildMatchupsOutput, presentation.BuildMatchupsOutput)


if __name__ == "__main__":
    unittest.main()
