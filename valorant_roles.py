"""Read a Valorant rank from the names of a member's Discord roles."""
from __future__ import annotations

import re
from collections.abc import Iterable

_RANK_NAMES = (
    "iron", "bronze", "silver", "gold", "platinum", "diamond", "ascendant", "immortal", "radiant"
)
_ROLE_PATTERN = re.compile(
    r"^(?:(?:valorant|valo|val|rank(?:ed)?)\s*(?:[:|·-]\s*)?)?"
    r"(iron|bronze|silver|gold|platinum|diamond|ascendant|immortal|radiant)"
    r"(?:\s*(1|2|3|i{1,3}))?"
    r"(?:\s*(?:[:|·-]\s*)?(?:valorant|valo|val|rank(?:ed)?))?$",
    re.IGNORECASE,
)
_TIER_INDEX = {name: index for index, name in enumerate(_RANK_NAMES)}
_ROMAN_TIERS = {"i": 1, "ii": 2, "iii": 3}


def is_valorant_game(game_name: str) -> bool:
    normalized = re.sub(r"[^a-z0-9]", "", game_name.casefold())
    return normalized in {"valorant", "valo", "val"}


def parse_valorant_rank(role_name: str) -> tuple[str, int] | None:
    """Return a display label and sort value for a recognizable rank role."""
    cleaned = re.sub(r"[\[\](){}]", " ", role_name.strip())
    cleaned = re.sub(r"^[^\w]+|[^\w]+$", "", cleaned, flags=re.UNICODE)
    match = _ROLE_PATTERN.fullmatch(cleaned)
    if match is None:
        return None

    tier_name, raw_division = match.groups()
    tier_name = tier_name.lower()
    display_name = tier_name.title()

    if tier_name == "radiant":
        return display_name, len(_RANK_NAMES) * 3

    division = None
    if raw_division:
        division = int(raw_division) if raw_division.isdigit() else _ROMAN_TIERS[raw_division.lower()]
        display_name = f"{display_name} {division}"

    rank_score = _TIER_INDEX[tier_name] * 3 + (division or 2)
    return display_name, rank_score


def valorant_rank_from_roles(roles: Iterable[object]) -> str | None:
    """Return the highest recognizable Valorant rank in a member's role list."""
    matches = [
        parsed
        for role in roles
        if (parsed := parse_valorant_rank(str(getattr(role, "name", role)))) is not None
    ]
    return max(matches, key=lambda match: match[1])[0] if matches else None