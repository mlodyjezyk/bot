"""Deterministic routing for gaming and community conversations."""
from __future__ import annotations

import unicodedata
import re
from dataclasses import dataclass
from enum import IntEnum


class ResponseTier(IntEnum):
    CHAT = 1
    LOCAL_GEAR = 2
    WEB_RESEARCH = 3
    PERSONALIZED = 4


@dataclass(frozen=True)
class Route:
    tier: ResponseTier
    use_catalog: bool
    use_web: bool
    use_profile: bool
    use_community_memory: bool
    use_advisor: bool = False


_GEAR_TERMS = (
    "mouse", "mysz", "myszk", "peryfer", "sprzet", "setup", "podklad", "mousepad",
    "skates", "slizg", "klawiatur", "monitor", "sluchawk", "headset", "mikrofon", "microphone",
    "interfejs audio", "audio interface", "interfejs", "dokana", "in-ear",
    "glass pad", "glass mousepad", "cloth pad", "cloth mousepad", "szklana podklad", "materialowa podklad",
    "sens", "edpi",
    "cm/360", "dpi", "polling", "kovaak", "aim trainer", "grip tape", "griptape",
)
_CURRENT_TERMS = (
    "aktual", "najnows", "teraz", "obecnie", "dzis", "cena", "kosztuje", "dostepn",
    "promocj", "patch", "sezon", "meta", "premier", "sprawdz w internecie", "sprawdz w necie",
    "przeszukaj internet", "wyszukaj",
    "search the web", "latest", "current price", "available now", "right now",
)
_PERSONAL_TERMS = (
    "moj", "moja", "moje", "moim", "u mnie", "mam teraz", "moj profil", "moje preferencje",
    "pod moje", "dla mnie", "polec", "rekomenduj", "dopasuj", "my setup", "my profile",
    "my preferences", "recommend", "for me",
)
_PROFILE_TERMS = ("profil", "ranga", "rank", "ustawienia", "preferencj", "benchmark", "pb")
_RESEARCH_TERMS = (
    "porownaj", "porownanie", "roznic", "zweryfikuj", "sprawdz zrodla", "zrob research",
    "deep dive", "compare", "verify sources", "research this",
)
_PURCHASE_ADVICE_TERMS = (
    "polec", "rekomenduj", "wyszukaj", "poszukaj", "szukaj", "znajdz", "propozycj",
    "co kupic", "warto kupic", "najlepsz", "recommend", "suggest", "find me", "search for",
    "best",
)
_BUDGET_PATTERN = re.compile(
    r"\b(?:do|under|below|ponizej|za)\s*[$€]?\s*\d{2,5}\s*(?:zl|pln|eur|€|\$)?\b"
)


def _normalize(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text.casefold())
    without_marks = "".join(char for char in normalized if not unicodedata.combining(char))
    return without_marks.replace("ł", "l")


def _contains_any(text: str, terms: tuple[str, ...]) -> bool:
    return any(term in text for term in terms)


def route_message(text: str) -> Route:
    """Select only the response capabilities indicated by the user's request."""
    normalized = _normalize(text)
    is_gear_related = _contains_any(normalized, _GEAR_TERMS) or bool(re.search(r"\biems?\b", normalized))
    asks_for_current_info = _contains_any(normalized, _CURRENT_TERMS)
    asks_for_personalization = _contains_any(normalized, _PERSONAL_TERMS)
    asks_about_profile = _contains_any(normalized, _PROFILE_TERMS)
    asks_for_research = _contains_any(normalized, _RESEARCH_TERMS)
    asks_for_purchase_advice = (
        is_gear_related
        and (
            _contains_any(normalized, _PURCHASE_ADVICE_TERMS)
            or bool(_BUDGET_PATTERN.search(normalized))
        )
    )

    if asks_for_personalization and (is_gear_related or asks_about_profile):
        tier = ResponseTier.PERSONALIZED
    elif asks_for_current_info or asks_for_research:
        tier = ResponseTier.WEB_RESEARCH
    elif is_gear_related or asks_about_profile:
        tier = ResponseTier.LOCAL_GEAR
    else:
        tier = ResponseTier.CHAT

    return Route(
        tier=tier,
        use_catalog=tier >= ResponseTier.LOCAL_GEAR,
        use_web=tier >= ResponseTier.WEB_RESEARCH,
        use_profile=tier >= ResponseTier.PERSONALIZED,
        use_community_memory=tier >= ResponseTier.PERSONALIZED,
        use_advisor=asks_for_purchase_advice,
    )


def personal_context_user_ids(
    author_id: int,
    replied_to_author_id: int | None = None,
    bot_id: int | None = None,
) -> list[int]:
    """Return only the current user and an explicitly replied-to human target."""
    user_ids = [author_id]
    if replied_to_author_id and replied_to_author_id != author_id and replied_to_author_id != bot_id:
        user_ids.append(replied_to_author_id)
    return user_ids


def select_channel_context(
    messages: list[tuple[int, str, str]],
    author_id: int,
    replied_to_author_id: int | None = None,
    bot_id: int | None = None,
    *,
    isolate_personal: bool,
) -> list[tuple[int, str, str]]:
    """Keep shared chat broad for conversation, but scope advice to its people."""
    if not isolate_personal:
        return messages
    allowed_ids = set(personal_context_user_ids(author_id, replied_to_author_id, bot_id))
    # Keep the bot's own replies available for follow-up references, while excluding
    # unrelated people whose budgets or preferences must not become personal context.
    if bot_id:
        allowed_ids.add(bot_id)
    return [entry for entry in messages if entry[0] in allowed_ids]
