import re
from typing import Any
from urllib.parse import urlparse

import requests

from custom_errors import KnownError
from data.add_decklist_data import AddDeck, AddCards, SelectArchetype
from tuple_conversions import Format, Card, Event


def GetMoxfieldDeckId(url_or_id: str) -> str:
  value = url_or_id.strip()
  if re.fullmatch(r"[a-zA-Z0-9_-]+", value):
    return value

  parsed_url = urlparse(value)
  if parsed_url.hostname not in {"moxfield.com", "www.moxfield.com"}:
    raise KnownError("Invalid Moxfield URL")

  path_parts = [part for part in parsed_url.path.split("/") if part]
  if len(path_parts) != 2 or path_parts[0] != "decks":
    raise KnownError("Invalid Moxfield URL")

  deck_id = path_parts[1]
  if not re.fullmatch(r"[a-zA-Z0-9_-]+", deck_id):
    raise KnownError("Invalid Moxfield URL")
  return deck_id


def _ParseMoxfieldCards(
  deck_data: dict[str, Any], format: Format
) -> list[tuple[int, str, bool]]:
  cards = []
  for board_name, is_mainboard in (("mainboard", True), ("sideboard", False)):
    board = deck_data.get(board_name) or {}
    for details in board.values():
      card = details.get("card") or {}
      card_name = card.get("name")
      quantity = details.get("quantity")
      if not isinstance(card_name, str) or not card_name.strip():
        raise KnownError("Moxfield returned an invalid decklist.")
      if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity <= 0:
        raise KnownError("Moxfield returned an invalid decklist.")

      legalities = card.get("legalities") or {}
      if legalities.get(format.moxfield_check.lower()) == "not_legal":
        raise KnownError(f"{card_name} is not legal in {format.format_name} format")

      cards.append((quantity, card_name, is_mainboard))
  return cards


async def GetMoxfieldArchetype(
  url:str,
  event:Event,
  format:Format,
  player_name:str
) -> str:
  moxfield_deck_id = GetMoxfieldDeckId(url)
  api_url = f"https://api2.moxfield.com/v2/decks/all/{moxfield_deck_id}"
  canonical_link = f"https://moxfield.com/decks/{moxfield_deck_id}"
  
  headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
  }

  try:
    response = requests.get(api_url, headers=headers)
    response.raise_for_status()
  except requests.exceptions.HTTPError as error:
    raise KnownError(
      "Unable to fetch the decklist from Moxfield. Check the link and try again."
    ) from error

  
  deck_data = response.json()
  parsed_cards = _ParseMoxfieldCards(deck_data, format)
  
  # Save the decklist in the db
  # 1) Make a new deck
  saved_deck_id = await AddDeck(player_name, event.id, canonical_link)
  if saved_deck_id is None:
    raise KnownError("Unable to add new deck")
  
  cards = [
    Card(saved_deck_id, quantity, card_name, is_mainboard)
    for quantity, card_name, is_mainboard in parsed_cards
  ]

  # 2) Input qty and card names for decklist
  await AddCards(saved_deck_id, cards)

  # 3) Determine Archetype
  archetype_guess = await SelectArchetype(cards, format)
    
  return archetype_guess