"""Profile-specific persistence and derived aim-profile values."""
from __future__ import annotations

import math
import sqlite3
import time

from sens import SensError, cm_per_360, find_game, resolve_yaw

MAX_PROFILE_BENCHMARKS = 12
BenchmarkRow = tuple[str, float, float]


def create_benchmarks_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS member_benchmarks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            scenario_key TEXT NOT NULL,
            scenario TEXT NOT NULL,
            score REAL NOT NULL CHECK (score > 0),
            recorded_at REAL NOT NULL,
            UNIQUE (user_id, scenario_key)
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_benchmarks_user_date "
        "ON member_benchmarks(user_id, recorded_at DESC)"
    )


def list_benchmarks(
    conn: sqlite3.Connection,
    user_id: int,
    limit: int = MAX_PROFILE_BENCHMARKS,
) -> list[BenchmarkRow]:
    rows = conn.execute(
        """
        SELECT scenario, score, recorded_at FROM member_benchmarks
        WHERE user_id = ? ORDER BY recorded_at DESC, id DESC LIMIT ?
        """,
        (user_id, max(1, min(limit, MAX_PROFILE_BENCHMARKS))),
    ).fetchall()
    return [(str(scenario), float(score), float(recorded_at)) for scenario, score, recorded_at in rows]


def upsert_benchmark(
    conn: sqlite3.Connection,
    user_id: int,
    scenario: str,
    score: float,
    recorded_at: float | None = None,
) -> list[BenchmarkRow]:
    clean_scenario = scenario.strip()
    normalized_scenario = clean_scenario.casefold()
    numeric_score = float(score)
    if not clean_scenario or len(clean_scenario) > 80:
        raise ValueError("Scenario must contain 1 to 80 characters.")
    if not math.isfinite(numeric_score) or numeric_score <= 0:
        raise ValueError("Score must be a positive finite number.")

    exists = conn.execute(
        "SELECT 1 FROM member_benchmarks WHERE user_id = ? AND scenario_key = ?",
        (user_id, normalized_scenario),
    ).fetchone()
    if not exists:
        total = conn.execute(
            "SELECT COUNT(*) FROM member_benchmarks WHERE user_id = ?", (user_id,)
        ).fetchone()[0]
        if total >= MAX_PROFILE_BENCHMARKS:
            raise ValueError(f"A profile can store up to {MAX_PROFILE_BENCHMARKS} benchmarks.")

    conn.execute(
        """
        INSERT INTO member_benchmarks(user_id, scenario_key, scenario, score, recorded_at)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(user_id, scenario_key) DO UPDATE SET
            scenario = excluded.scenario,
            score = excluded.score,
            recorded_at = excluded.recorded_at
        """,
        (
            user_id,
            normalized_scenario,
            clean_scenario,
            numeric_score,
            recorded_at if recorded_at is not None else time.time(),
        ),
    )
    conn.commit()
    return list_benchmarks(conn, user_id)


def delete_benchmark(conn: sqlite3.Connection, user_id: int, scenario: str) -> bool:
    cursor = conn.execute(
        "DELETE FROM member_benchmarks WHERE user_id = ? AND scenario_key = ?",
        (user_id, scenario.strip().casefold()),
    )
    conn.commit()
    return cursor.rowcount > 0


def cm_after_profile_change(
    *,
    changed: bool,
    manual_cm: float | None,
    dpi: int | float | None,
    sensitivity: str | float | None,
    game_name: str | None,
) -> float | None:
    """Return a manual override, a fresh calculation, or zero to clear stale data."""
    if manual_cm is not None:
        return float(manual_cm)
    if not changed:
        return None
    if not dpi or not sensitivity or not game_name:
        return 0.0
    try:
        sens_value = float(str(sensitivity).replace(",", "."))
        if not 0 < sens_value <= 10000:
            return 0.0
        game = find_game(str(game_name))
        return cm_per_360(sens_value, float(dpi), resolve_yaw(game))
    except (SensError, TypeError, ValueError, OverflowError):
        return 0.0
