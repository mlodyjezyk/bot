import csv
import unittest
from pathlib import Path

from db import connect, import_mice_csv, import_mouse_offers_csv
from products import MouseFilter, search_mice


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class MouseCatalogTests(unittest.TestCase):
    def setUp(self) -> None:
        self.conn = connect(":memory:")

    def tearDown(self) -> None:
        self.conn.close()

    def test_seed_imports_all_listed_mouse_variants_with_sources(self) -> None:
        seed = PROJECT_ROOT / "mice_seed.csv"
        count = import_mice_csv(self.conn, seed)
        rows = self.conn.execute("SELECT brand, model, source_url, verified_on FROM mice").fetchall()

        with seed.open(encoding="utf-8", newline="") as handle:
            expected = [(r["brand"], r["model"], r["source_url"], r["verified_on"]) for r in csv.DictReader(handle)]
        self.assertEqual(count, len(expected))
        self.assertCountEqual([tuple(row) for row in rows], expected)
        self.assertEqual(seed.read_bytes(), (PROJECT_ROOT / "database" / "mice_seed.csv").read_bytes())

    def test_offer_import_has_five_dated_snapshots(self) -> None:
        import_mice_csv(self.conn, PROJECT_ROOT / "mice_seed.csv")
        count = import_mouse_offers_csv(self.conn, PROJECT_ROOT / "mouse_offers_seed.csv")

        rows = self.conn.execute("SELECT price_pln, product_url, checked_on FROM mouse_offers").fetchall()
        self.assertEqual(count, 5)
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(row[0] > 0 and row[1] and row[2] == "2026-12-17" for row in rows))

    def test_price_filter_uses_only_available_fresh_pln_offers(self) -> None:
        self.conn.executemany(
            """INSERT INTO mice (brand, model, connection, msrp, msrp_currency, source_url, verified_on)
               VALUES (?, ?, 'wireless', ?, ?, 'https://example.com/specs', '2026-12-17')""",
            [
                ("Example", "Fresh offer", 999, "EUR"),
                ("Example", "Stale offer", 99, "PLN"),
                ("Example", "Unavailable offer", 50, "PLN"),
                ("Example", "No offer", 25, "PLN"),
            ],
        )
        checked_recently = self.conn.execute("SELECT date('now', '-10 days')").fetchone()[0]
        checked_stale = self.conn.execute("SELECT date('now', '-31 days')").fetchone()[0]
        self.conn.executemany(
            """INSERT INTO mouse_offers
               (brand, model, retailer, price_pln, available, product_url, checked_on)
               VALUES ('Example', ?, ?, ?, ?, 'https://example.com/offer', ?)""",
            [
                ("Fresh offer", "Shop", 190, 1, checked_recently),
                ("Stale offer", "Shop", 99, 1, checked_stale),
                ("Unavailable offer", "Shop", 50, 0, checked_recently),
            ],
        )

        rows = search_mice(self.conn, MouseFilter(max_price=200))

        self.assertEqual([row["model"] for row in rows], ["Fresh offer"])
        self.assertEqual(rows[0]["current_offer_pln"], 190)


if __name__ == "__main__":
    unittest.main()
