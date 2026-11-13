"""Discord-independent formatting model for event decklists."""

from dataclasses import dataclass

from tuple_conversions import Card, Deck


@dataclass(frozen=True)
class DecklistPresentation:
    title: str
    description: str
    link: str


def build_decklist_presentations(
    decks: list[Deck], cards: list[Card]
) -> list[DecklistPresentation]:
    """Format deck and card records into display-ready values."""
    cards_by_deck: dict[int, tuple[list[str], list[str]]] = {}
    for card in cards:
        mainboard, sideboard = cards_by_deck.setdefault(card.deck_id, ([], []))
        target = mainboard if card.is_mainboard else sideboard
        target.append(f"{card.quantity} {card.card_name}")

    presentations = []
    for deck in decks:
        mainboard, sideboard = cards_by_deck.get(deck.id, ([], []))
        description = (
            "Mainboard\n---------\n"
            + "\n".join(mainboard)
            + "\n\nSideboard\n---------\n"
            + "\n".join(sideboard)
        )
        presentations.append(
            DecklistPresentation(
                title=(
                    f"{deck.archetype_played} "
                    f"({deck.wins} - {deck.losses} - {deck.draws})"
                ),
                description=description,
                link=deck.link.strip() if deck.link and deck.link.strip() else "No link",
            )
        )
    return presentations
