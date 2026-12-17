"""Sensitivity maths for the gamer bot. Pure functions: no Discord, no LLM, no network.

A game turns the camera by a fixed angle per mouse count at sensitivity 1: its "yaw".
Matching two games means matching the distance (cm/360) the mouse travels for a full turn:

    target_sens = source_sens * source_yaw / target_yaw
    cm_per_360  = 914.4 / (dpi * sens * yaw)        # 914.4 = 360 degrees * 2.54 cm/inch

Yaw values are the ones public converter sites agree on; studios rarely publish them.
Only hipfire / 360-degree distance is converted. Scoped (ADS) sensitivity is NOT.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

CM_360_CONSTANT = 914.4


class SensError(ValueError):
    """Raised for unknown games, missing yaw values or invalid numbers."""


@dataclass(frozen=True)
class Game:
    key: str
    name: str
    yaw: float | None          # degrees per count at sensitivity 1; None = not known
    status: str                # "community" | "unverified" | "disputed"
    aliases: tuple[str, ...] = ()
    note: str = ""


_GAME_LIST = [
    Game("valorant", "Valorant", 0.07, "community", ("valo", "val")),
    Game("cs2", "Counter-Strike 2", 0.022, "community",
         ("cs", "csgo", "counterstrike", "source")),
    Game("apex", "Apex Legends", 0.022, "community", ("apexlegends",)),
    Game("ow2", "Overwatch 2", 0.0066, "community", ("overwatch", "ow")),
    Game("fortnite", "Fortnite", 0.005555, "community", ("fn",),
         "Enter the X-axis sensitivity in percent."),
    Game("warzone", "Call of Duty (Warzone / MW / BO6)", 0.0066, "community",
         ("cod", "callofduty", "mw", "mw3", "modernwarfare", "bo6", "blackops6"),
         "Hipfire / 360 only. Call of Duty ADS uses a monitor distance coefficient, not converted here."),
    Game("pubg", "PUBG", 0.002222, "unverified", (),
         "General/hipfire slider only. The slider scale may not be linear: check the result in game."),
    Game("marvel_rivals", "Marvel Rivals", None, "disputed", ("mr", "rivals"),
         "Sources disagree on its yaw (some say identical to Overwatch 2, others give a different "
         "scale), so no value is built in. Measure it yourself, see README."),
]

GAMES: dict[str, Game] = {g.key: g for g in _GAME_LIST}


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


_INDEX: dict[str, Game] = {}
for _g in _GAME_LIST:
    for _name in (_g.key, _g.name, *_g.aliases):
        _INDEX[_norm(_name)] = _g


def find_game(name: str) -> Game:
    game = _INDEX.get(_norm(name))
    if game is None:
        supported = ", ".join(g.name for g in _GAME_LIST)
        raise SensError(f"Unknown game: {name!r}. Supported: {supported}.")
    return game


def _positive(label: str, value: float) -> None:
    if not value or value <= 0:
        raise SensError(f"{label} must be a positive number.")


def resolve_yaw(game: Game, custom_yaws: dict[str, float] | None = None) -> float:
    if custom_yaws and game.key in custom_yaws:
        _positive(f"custom yaw for {game.name}", custom_yaws[game.key])
        return custom_yaws[game.key]
    if game.yaw is None:
        raise SensError(f"{game.name}: {game.note}")
    return game.yaw


def cm_per_360(sens: float, dpi: float, yaw: float) -> float:
    _positive("sensitivity", sens)
    _positive("dpi", dpi)
    _positive("yaw", yaw)
    return CM_360_CONSTANT / (dpi * sens * yaw)


def edpi(sens: float, dpi: float) -> float:
    return sens * dpi


def yaw_from_measurement(cm360: float, dpi: float, sens: float) -> float:
    """Work out a game's yaw from a physical measurement (cm of mouse travel per 360 turn)."""
    _positive("cm per 360", cm360)
    _positive("dpi", dpi)
    _positive("sensitivity", sens)
    return CM_360_CONSTANT / (cm360 * dpi * sens)


@dataclass(frozen=True)
class Conversion:
    from_game: str
    to_game: str
    from_sens: float
    to_sens: float
    dpi: float
    from_edpi: float
    to_edpi: float
    cm_per_360: float
    warnings: tuple[str, ...]

    @property
    def in_per_360(self) -> float:
        return self.cm_per_360 / 2.54


def convert(from_game: str, sens: float, to_game: str, *, dpi: float,
            custom_yaws: dict[str, float] | None = None) -> Conversion:
    src, dst = find_game(from_game), find_game(to_game)
    _positive("sensitivity", sens)
    _positive("dpi", dpi)
    src_yaw = resolve_yaw(src, custom_yaws)
    dst_yaw = resolve_yaw(dst, custom_yaws)

    to_sens = sens * src_yaw / dst_yaw

    warnings: list[str] = []
    for game in (src, dst):
        if game.status != "community":
            msg = f"{game.name}: value is {game.status}. {game.note}"
        elif game.note:
            msg = f"{game.name}: {game.note}"
        else:
            continue
        if msg not in warnings:
            warnings.append(msg)

    return Conversion(
        from_game=src.name, to_game=dst.name,
        from_sens=sens, to_sens=to_sens, dpi=dpi,
        from_edpi=edpi(sens, dpi), to_edpi=edpi(to_sens, dpi),
        cm_per_360=cm_per_360(sens, dpi, src_yaw),
        warnings=tuple(warnings),
    )
