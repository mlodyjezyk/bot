"""Read the paired, source-backed hardware recommendation CSV files."""
from __future__ import annotations

import csv
import re
import unicodedata
from datetime import date, timedelta
from pathlib import Path

DATABASE_DIR = Path(__file__).with_name("database")

CATALOGS: dict[str, tuple[str, ...]] = {
    "mice": ("mysz", "myszy", "myszka", "mouse", "mice"),
    "keyboards": ("klawiatur", "keyboard", "keyboards", "rapid trigger", "hall effect"),
    "mousepads_cloth": ("cloth", "materialow", "materialowa", "materialowy"),
    "mousepads_glass": ("glass", "szklan", "szklo"),
    "microphones": ("mikrofon", "microphone", "microphones", "mic"),
    "audio_interfaces": ("interfejs audio", "interfejsy audio", "audio interface", "audio interfaces", "interface"),
    "iems": ("iem", "iems", "dokana", "in-ear", "in ear"),
    "headphones": ("sluchawk", "headphone", "headset", "nauszn"),
    "monitors": ("monitor", "monitory", "display"),
    "skates_cloth": ("slizgacz", "stopki", "stopk", "skates"),
    "skates_glass": ("slizgacz", "stopki", "stopk", "skates"),
    "grips": ("grip tape", "griptape", "tasma antyposlizgowa"),
    "sleeves": ("rekaw", "sleeve"),
}

_PAD_TERMS = ("podklad", "mousepad", "mouse pad")
_DO_NOT_BUY = "NIE KUPUJ: "
CATALOG_CONTEXT_CHARS = 4800
_MODEL_ALIASES = {
    "dragonfly r1 pro": ("r1 pro",),
    "g102 lightsync": ("g102",),
    "x3": ("x3",),
    "v8": ("v8",),
}
_REQUIRED_COLUMNS = {
    "brand", "model", "key_data", "recommended_for", "avoid_when",
    "comparison_basis", "source_url", "verified_on",
}


def _normalize(text: str) -> str:
    folded = unicodedata.normalize("NFKD", text.casefold())
    return "".join(char for char in folded if not unicodedata.combining(char)).replace("ł", "l")


def categories_for(text: str) -> list[str]:
    """Return product categories explicitly mentioned in a query."""
    normalized = _normalize(text)
    categories: list[str] = []
    has_pad = any(term in normalized for term in _PAD_TERMS) or bool(re.search(r"\bpads?\b", normalized))
    for category, terms in CATALOGS.items():
        if category == "mice":
            if ("mysz" in normalized or "mice" in normalized or ("mouse" in normalized and not has_pad)):
                categories.append(category)
        elif category == "mousepads_cloth":
            if has_pad and any(term in normalized for term in CATALOGS[category]):
                categories.append(category)
        elif category == "mousepads_glass":
            if has_pad and any(term in normalized for term in CATALOGS[category]):
                categories.append(category)
        elif category.startswith("skates_"):
            if any(term in normalized for term in terms):
                surface = category.split("_", 1)[1]
                other = "glass" if surface == "cloth" else "cloth"
                surface_mentioned = any(term in normalized for term in CATALOGS[f"mousepads_{surface}"])
                other_mentioned = any(term in normalized for term in CATALOGS[f"mousepads_{other}"])
                if surface_mentioned or not other_mentioned:
                    categories.append(category)
        elif any(term in normalized for term in terms):
            categories.append(category)
    if has_pad and not any(category.startswith("mousepads_") for category in categories):
        categories.extend(("mousepads_cloth", "mousepads_glass"))
    return categories


def _read_rows(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        return []
    with path.open(newline="", encoding="utf-8") as source:
        reader = csv.DictReader(source)
        missing = _REQUIRED_COLUMNS - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f"{path} is missing required columns: {', '.join(sorted(missing))}")
        return list(reader)


def _format_row(row: dict[str, str], *, avoid: bool, offer_cutoff: str, today: str) -> str:
    identity = " ".join(part for part in (row.get("brand", "").strip(), row.get("model", "").strip()) if part)
    fragments = [identity]
    if row.get("price_band_pln", "").strip():
        fragments.append(f"Budget tier (not live price): {row['price_band_pln'].strip()} PLN")
    checked = row.get("price_checked_on", "").strip()
    if row.get("observed_price_pln", "").strip() and offer_cutoff <= checked <= today:
        fragments.append(
            f"Observed offer: {row['observed_price_pln'].strip()} PLN (checked {row.get('price_checked_on', '').strip()})"
        )
    if row.get("key_data", "").strip():
        fragments.append(row["key_data"].strip())
    if avoid:
        caveat = row.get("avoid_when", "").strip()
        if caveat.startswith(_DO_NOT_BUY):
            fragments.append(f"Do not buy for this use: {caveat.removeprefix(_DO_NOT_BUY)}")
        elif caveat:
            fragments.append(f"Avoid when: {caveat}")
    else:
        if row.get("recommended_for", "").strip():
            fragments.append(f"Best fit: {row['recommended_for'].strip()}")
        if row.get("avoid_when", "").strip():
            fragments.append(f"Caveat: {row['avoid_when'].strip()}")
    if row.get("comparison_basis", "").strip():
        fragments.append(f"Comparison: {row['comparison_basis'].strip()}")
    fragments.append(f"Source: {row['source_url'].strip()} (checked {row['verified_on'].strip()})")
    if row.get("review_url", "").strip():
        fragments.append(f"Independent review: {row['review_url'].strip()}")
    return "- " + "; ".join(fragments)


def format_catalog_context(text: str) -> str:
    """Format relevant recommendations and contextual avoid entries for a prompt."""
    sections: list[str] = []
    named_categories = set(categories_for(text))
    query = _normalize(text)
    today = date.today()
    offer_cutoff = (today - timedelta(days=30)).isoformat()

    def mentions(row: dict[str, str]) -> bool:
        model = _normalize(row["model"].strip())
        names = ((model,) if len(model) >= 4 else ()) + _MODEL_ALIASES.get(model, ())
        suffix = r"(?!\s+max\b)" if model == "dragonfly r1 pro" else ""
        return any(re.search(rf"(?<!\w){re.escape(name)}(?![\w+-]){suffix}", query) for name in names)

    selected = []
    for category in CATALOGS:
        recommendations = _read_rows(DATABASE_DIR / f"{category}.csv")
        avoid_entries = _read_rows(DATABASE_DIR / f"{category}_avoid.csv")
        if category not in named_categories:
            recommendations = [row for row in recommendations if mentions(row)]
            avoid_entries = [row for row in avoid_entries if mentions(row)]
        if not recommendations and not avoid_entries:
            continue
        selected.append((category, recommendations, avoid_entries))

    selected.sort(key=lambda entry: not any(mentions(row) for row in entry[1] + entry[2]))
    remaining = CATALOG_CONTEXT_CHARS
    for index, (category, recommendations, avoid_entries) in enumerate(selected):
        allowance = remaining // (len(selected) - index)
        title = f"[Local curated catalog: {category}]"
        size = len(title) + 2
        groups = (
            ("Recommended options:", recommendations, False, 4),
            ("Do not buy for the stated use:", [r for r in avoid_entries if r["avoid_when"].startswith(_DO_NOT_BUY)], True, 2),
            ("Avoid for these use cases:", [r for r in avoid_entries if not r["avoid_when"].startswith(_DO_NOT_BUY)], True, 1),
        )
        # Reserve room for actual matches and warnings before filling with general picks.
        kept = [[] for _ in groups]
        for only_named in (True, False):
            for group_index in (1, 2, 0):
                heading, rows, is_avoid, limit = groups[group_index]
                for row in rows:
                    if len(kept[group_index]) >= limit or mentions(row) != only_named:
                        continue
                    line = _format_row(row, avoid=is_avoid, offer_cutoff=offer_cutoff, today=today.isoformat())
                    addition = len(line) + 1 + (len(heading) + 1 if not kept[group_index] else 0)
                    if size + addition > allowance:
                        continue
                    kept[group_index].append(line)
                    size += addition
        if any(kept):
            lines = [title]
            for (heading, _, _, _), rows in zip(groups, kept):
                if rows:
                    lines.extend([heading, *rows])
            sections.append("\n".join(lines))
            remaining -= size
    return "\n\n".join(sections)
