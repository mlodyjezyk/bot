"""Query layer: turn a user's requirements into a shortlist. Plain code, no LLM.

The model should only EXPLAIN the shortlist this returns; it should not invent specs.
Rows with an unknown value (NULL) never match a filter on that value.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass

CONNECTIONS = {"wired", "wireless"}


@dataclass
class MouseFilter:
    max_weight_g: float | None = None
    min_length_mm: float | None = None
    max_length_mm: float | None = None
    max_width_mm: float | None = None
    shape: str | None = None
    connection: str | None = None          # "wired" or "wireless"
    max_price: float | None = None         # fresh store offer in PLN, checked within 30 days
    min_polling_hz: int | None = None
    limit: int = 10


def search_mice(conn: sqlite3.Connection, f: MouseFilter) -> list[sqlite3.Row]:
    clauses: list[str] = []
    params: list[object] = []

    def add(clause: str, value: object) -> None:
        clauses.append(clause)
        params.append(value)

    if f.max_weight_g is not None:
        add("weight_g <= ?", f.max_weight_g)
    if f.min_length_mm is not None:
        add("length_mm >= ?", f.min_length_mm)
    if f.max_length_mm is not None:
        add("length_mm <= ?", f.max_length_mm)
    if f.max_width_mm is not None:
        add("width_mm <= ?", f.max_width_mm)
    if f.shape:
        add("shape = ?", f.shape)
    if f.connection:
        if f.connection not in CONNECTIONS:
            raise ValueError(f"connection must be one of {sorted(CONNECTIONS)}")
        add("(connection = ? OR connection = 'both')", f.connection)
    if f.max_price is not None:
        add("current_offer_pln <= ?", f.max_price)
    if f.min_polling_hz is not None:
        add("max_polling_hz >= ?", f.min_polling_hz)

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"""
        WITH fresh_offers AS (
            SELECT brand, model, retailer, price_pln, product_url, checked_on,
                   ROW_NUMBER() OVER (
                       PARTITION BY brand, model
                       ORDER BY price_pln ASC, checked_on DESC, retailer ASC
                   ) AS offer_rank
            FROM mouse_offers
            WHERE available = 1 AND checked_on >= date('now', '-30 days')
        ), catalog AS (
            SELECT mice.*,
                   fresh_offers.price_pln AS current_offer_pln,
                   fresh_offers.retailer AS current_offer_retailer,
                   fresh_offers.product_url AS current_offer_url,
                   fresh_offers.checked_on AS current_offer_checked_on
            FROM mice
            LEFT JOIN fresh_offers
              ON fresh_offers.brand = mice.brand
             AND fresh_offers.model = mice.model
             AND fresh_offers.offer_rank = 1
        )
        SELECT * FROM catalog {where}
        ORDER BY current_offer_pln IS NULL, current_offer_pln,
                 weight_g IS NULL, weight_g
        LIMIT ?
    """
    params.append(max(1, min(f.limit, 50)))
    return conn.execute(sql, params).fetchall()
