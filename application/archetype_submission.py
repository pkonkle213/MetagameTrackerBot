"""Application rules for preparing a submitted archetype."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from custom_errors import KnownError

ValidateCandidate = Callable[[str], Awaitable[None]]
ImportDeck = Callable[[str], Awaitable[tuple[str, str, bool]]]


@dataclass(frozen=True)
class PreparedArchetypeSubmission:
    archetypes: tuple[str, ...]
    moxfield_error: str


async def prepare_archetype_submission(
    *,
    archetype: str,
    moxfield_link: str | None,
    validate_candidate: ValidateCandidate,
    import_deck: ImportDeck,
) -> PreparedArchetypeSubmission:
    """Validate and order the user-entered and Moxfield-imported archetypes."""
    await validate_candidate(archetype)

    archetypes: list[str] = []
    moxfield_error = ""
    if moxfield_link:
        imported, moxfield_error, succeeded = await import_deck(moxfield_link)
        if succeeded:
            if not imported:
                raise KnownError("No archetype submitted. Please try again.")
            await validate_candidate(imported)
            archetypes.append(imported)
            if archetype:
                archetypes.append(archetype)

    if not archetypes and archetype:
        archetypes.append(archetype)
    if not archetypes:
        raise KnownError("No archetype submitted. Please try again." + moxfield_error)

    return PreparedArchetypeSubmission(tuple(archetypes), moxfield_error)
