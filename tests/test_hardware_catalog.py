import csv
import unittest
from datetime import date

from hardware_catalog import CATALOG_CONTEXT_CHARS, DATABASE_DIR, categories_for, format_catalog_context


class HardwareCatalogTests(unittest.TestCase):
    def test_each_category_has_recommendations_and_avoid_file(self) -> None:
        categories = (
            "mice", "keyboards", "mousepads_cloth", "mousepads_glass", "microphones",
            "audio_interfaces", "headphones", "iems", "monitors",
        )
        for category in categories:
            with self.subTest(category=category):
                self.assertTrue((DATABASE_DIR / f"{category}.csv").is_file())
                self.assertTrue((DATABASE_DIR / f"{category}_avoid.csv").is_file())

    def test_all_rows_have_source_and_verification_date(self) -> None:
        for path in DATABASE_DIR.glob("*.csv"):
            if path.name.endswith("_seed.csv"):
                continue  # These files have different schemas, covered by test_products.
            with self.subTest(path=path.name), path.open(newline="", encoding="utf-8") as source:
                rows = list(csv.DictReader(source))
                self.assertTrue(rows)
                for row in rows:
                    self.assertTrue(row["brand"].strip())
                    self.assertTrue(row["model"].strip())
                    self.assertTrue(row["source_url"].startswith("https://"))
                    self.assertEqual(date.fromisoformat(row["verified_on"]).isoformat(), row["verified_on"])
                    self.assertTrue(row["comparison_basis"].strip())

    def test_detects_gear_categories_and_separates_pad_material(self) -> None:
        self.assertEqual(categories_for("mysz bezprzewodowa"), ["mice"])
        self.assertEqual(categories_for("podkładka cloth"), ["mousepads_cloth"])
        self.assertEqual(categories_for("glass mousepad"), ["mousepads_glass"])
        self.assertEqual(categories_for("mikrofon i interfejs audio"), ["microphones", "audio_interfaces"])
        self.assertEqual(categories_for("słuchawki IEM"), ["iems", "headphones"])

    def test_context_contains_recommendations_avoid_cases_and_sources(self) -> None:
        context = format_catalog_context("poleć mi szklany mousepad")
        self.assertIn("WALLHACK SP-004", context)
        self.assertIn("Avoid for these use cases", context)
        self.assertIn("https://prosettings.net/reviews/wallhack-sp-004/", context)

    def test_named_mouse_gets_only_its_advice_without_a_category(self) -> None:
        context = format_catalog_context("Czy warto kupić M510?")
        self.assertIn("Logitech M510", context)
        self.assertIn("Do not buy for this use", context)
        self.assertIn("https://www.logitech.com/", context)
        self.assertNotIn("Logitech M185", context)

    def test_mouse_advice_distinguishes_caveats_from_strong_warnings(self) -> None:
        context = format_catalog_context("Poleć mysz do FPS")
        self.assertIn("Recommended options:\n- VXE Dragonfly R1 Pro", context)
        self.assertIn("Do not buy for the stated use:\n- Attack Shark X3", context)
        self.assertIn("Avoid for these use cases:", context)

    def test_g102_short_name_returns_a_caveat_not_an_fps_recommendation(self) -> None:
        context = format_catalog_context("Czy G102 ma sens do CS2?")
        self.assertIn("Logitech G102 LIGHTSYNC", context)
        self.assertIn("Avoid for these use cases:", context)
        self.assertNotIn("Recommended options:", context)
        self.assertNotIn("Do not buy", context)

    def test_scyrox_v8_and_v8s_are_distinct_models(self) -> None:
        context = format_catalog_context("Czy Scyrox V8 ma sens do Valoranta?")
        self.assertIn("Scyrox V8;", context)
        self.assertNotIn("Scyrox V8S;", context)
        self.assertNotIn("Scyrox V8;", format_catalog_context("Czy Scyrox V8S ma sens?"))

    def test_short_r1_pro_name_does_not_match_pro_max(self) -> None:
        self.assertIn("PAW3395", format_catalog_context("Czy R1 Pro ma sens?"))
        self.assertNotIn("VXE Dragonfly R1 Pro;", format_catalog_context("Czy R1 Pro Max ma sens?"))

    def test_multi_category_request_stays_within_budget_and_keeps_named_warning(self) -> None:
        context = format_catalog_context("X3, klawiatura, monitor, słuchawki IEM, mikrofon, podkładka glass")
        self.assertLessEqual(len(context), CATALOG_CONTEXT_CHARS)
        self.assertIn("Attack Shark X3", context)
        self.assertIn("https://www.rtings.com/mouse/reviews/attack-shark/x3", context)


if __name__ == "__main__":
    unittest.main()
