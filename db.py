"""SQLite helpers: open the database and import products from CSV."""
from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

SCHEMA_PATH = Path(__file__).with_name("schema.sql")

MOUSE_COLUMNS = [
    "brand", "model", "weight_g", "length_mm", "width_mm", "height_mm", "shape", "connection",
    "sensor", "max_dpi", "max_polling_hz", "release_year", "msrp", "msrp_currency", "notes",
    "source_url", "verified_on",
]
MOUSE_OFFER_COLUMNS = [
    "brand", "model", "retailer", "price_pln", "available", "product_url", "checked_on",
]


def connect(path: str | Path = ":memory:") -> sqlite3.Connection:
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    mouse_columns = {row[1] for row in conn.execute("PRAGMA table_info(mice)")}
    if "notes" not in mouse_columns:
        conn.execute("ALTER TABLE mice ADD COLUMN notes TEXT")
    return conn


def import_mice_csv(conn: sqlite3.Connection, csv_path: str | Path) -> int:
    """Insert or update mice from a CSV file. Returns the number of rows imported.

    Rows without source_url / verified_on are rejected on purpose.
    """
    cols = ", ".join(MOUSE_COLUMNS)
    marks = ", ".join(f":{c}" for c in MOUSE_COLUMNS)
    updates = ", ".join(f"{c}=excluded.{c}" for c in MOUSE_COLUMNS if c not in ("brand", "model"))
    sql = (f"INSERT INTO mice ({cols}) VALUES ({marks}) "
           f"ON CONFLICT(brand, model) DO UPDATE SET {updates}")

    count = 0
    with open(csv_path, newline="", encoding="utf-8") as f:
        for line_no, row in enumerate(csv.DictReader(f), start=2):
            values = {c: (row.get(c) or "").strip() or None for c in MOUSE_COLUMNS}
            try:
                conn.execute(sql, values)
            except sqlite3.IntegrityError as exc:
                raise ValueError(f"{csv_path} line {line_no}: {exc}") from exc
            count += 1
    conn.commit()
    return count


def import_mouse_offers_csv(conn: sqlite3.Connection, csv_path: str | Path) -> int:
    """Insert or refresh dated Polish retail-price snapshots from CSV."""
    marks = ", ".join(f":{column}" for column in MOUSE_OFFER_COLUMNS)
    updates = ", ".join(
        f"{column}=excluded.{column}"
        for column in MOUSE_OFFER_COLUMNS
        if column not in ("brand", "model", "retailer")
    )
    sql = (
        f"INSERT INTO mouse_offers ({', '.join(MOUSE_OFFER_COLUMNS)}) VALUES ({marks}) "
        f"ON CONFLICT(brand, model, retailer) DO UPDATE SET {updates}"
    )

    count = 0
    with open(csv_path, newline="", encoding="utf-8") as source:
        for line_no, row in enumerate(csv.DictReader(source), start=2):
            values = {column: (row.get(column) or "").strip() or None for column in MOUSE_OFFER_COLUMNS}
            available_text = str(values["available"]).casefold()
            if available_text in {"true", "yes", "y"}:
                values["available"] = 1
            elif available_text in {"false", "no", "n"}:
                values["available"] = 0
            try:
                conn.execute(sql, values)
            except sqlite3.IntegrityError as exc:
                raise ValueError(f"{csv_path} line {line_no}: {exc}") from exc
            count += 1
    conn.commit()
    return count
