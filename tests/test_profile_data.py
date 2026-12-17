from __future__ import annotations

import sqlite3
import unittest

from profile_data import (
    MAX_PROFILE_BENCHMARKS,
    cm_after_profile_change,
    create_benchmarks_table,
    delete_benchmark,
    list_benchmarks,
    upsert_benchmark,
)
from sens import cm_per_360, find_game, resolve_yaw


class ProfileBenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        create_benchmarks_table(self.conn)

    def tearDown(self):
        self.conn.close()

    def test_upsert_is_case_insensitive_and_updates_existing_pb(self):
        upsert_benchmark(self.conn, 7, "VT 1w4ts", 1200, recorded_at=100)
        rows = upsert_benchmark(self.conn, 7, "vt 1W4TS", 1245, recorded_at=200)

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0], ("vt 1W4TS", 1245.0, 200.0))

    def test_limit_applies_per_user_and_existing_scenario_can_still_update(self):
        for index in range(MAX_PROFILE_BENCHMARKS):
            upsert_benchmark(self.conn, 7, f"Scenario {index}", index + 1, recorded_at=index)

        with self.assertRaises(ValueError):
            upsert_benchmark(self.conn, 7, "One too many", 99)

        updated = upsert_benchmark(self.conn, 7, "scenario 0", 50, recorded_at=100)
        self.assertEqual(len(updated), MAX_PROFILE_BENCHMARKS)
        self.assertEqual(updated[0][1], 50.0)
        self.assertEqual(len(list_benchmarks(self.conn, 8)), 0)

    def test_delete_matches_scenario_case_insensitively(self):
        upsert_benchmark(self.conn, 7, "VT Pasu", 812, recorded_at=100)

        self.assertTrue(delete_benchmark(self.conn, 7, "vt pasu"))
        self.assertFalse(delete_benchmark(self.conn, 7, "vt pasu"))
        self.assertEqual(list_benchmarks(self.conn, 7), [])


class ProfileSensitivityTests(unittest.TestCase):
    def test_changed_dpi_recalculates_using_saved_game_and_sensitivity(self):
        expected = cm_per_360(0.35, 1600, resolve_yaw(find_game("Valorant")))

        result = cm_after_profile_change(
            changed=True,
            manual_cm=None,
            dpi=1600,
            sensitivity="0.35",
            game_name="Valorant",
        )

        self.assertAlmostEqual(result, expected)

    def test_explicit_manual_cm360_takes_priority(self):
        self.assertEqual(
            cm_after_profile_change(
                changed=True,
                manual_cm=34.2,
                dpi=1600,
                sensitivity="0.35",
                game_name="Valorant",
            ),
            34.2,
        )

    def test_unknown_yaw_or_incomplete_inputs_clear_stale_value(self):
        unknown_yaw = cm_after_profile_change(
            changed=True,
            manual_cm=None,
            dpi=1600,
            sensitivity="0.35",
            game_name="Marvel Rivals",
        )
        incomplete = cm_after_profile_change(
            changed=True,
            manual_cm=None,
            dpi=1600,
            sensitivity="",
            game_name="Valorant",
        )

        self.assertEqual(unknown_yaw, 0.0)
        self.assertEqual(incomplete, 0.0)

    def test_unchanged_inputs_leave_saved_cm360_untouched(self):
        self.assertIsNone(
            cm_after_profile_change(
                changed=False,
                manual_cm=None,
                dpi=800,
                sensitivity="0.35",
                game_name="Valorant",
            )
        )


if __name__ == "__main__":
    unittest.main()
