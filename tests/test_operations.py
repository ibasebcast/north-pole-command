"""Regression tests for the public operations projection."""
import sys
import types
import unittest
from datetime import date
from pathlib import Path

package = types.ModuleType("npc_ops_test")
package.__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components/north_pole_command")]
sys.modules[package.__name__] = package
from npc_ops_test.operations import operations_view, save_operations, days_until_christmas


class OperationsTests(unittest.TestCase):
    def test_season_progress(self):
        early = operations_view(date(2026, 12, 1))
        late = operations_view(date(2026, 12, 25))
        self.assertLess(early["workshop"][0]["progress"], late["workshop"][0]["progress"])
        self.assertTrue(all(x["progress"] == 100 for x in late["workshop"]))
        self.assertEqual(days_until_christmas(date(2026, 12, 26)), 364)
        self.assertEqual(operations_view(date(2026, 7, 1))["workshop"][0]["progress"], 0)

    def test_projection_excludes_private_fields(self):
        data = operations_view(date(2026, 12, 15), {
            "household": "Public label", "notes": "secret",
            "members": [{"name": "Elf helper", "status": "Kindness mission", "note": "Keep helping", "private": "secret"}],
            "journal": {"secret": True}, "token_hash": "secret",
        })
        self.assertEqual(data["household"], "Public label")
        self.assertNotIn("secret", str(data))
        self.assertEqual(data["members"][0]["note"], "Keep helping")
        self.assertEqual(operations_view(date(2026, 12, 15))["members"], [])

    def test_validation_and_daily_stability(self):
        with self.assertRaises(ValueError):
            save_operations({"members": [{"name": "X", "status": "Unknown"}]})
        with self.assertRaises(ValueError):
            save_operations({"members": [{}] * 21})
        day = date(2026, 12, 15)
        self.assertEqual(operations_view(day), operations_view(day))
        self.assertNotEqual(operations_view(day)["dispatch"], operations_view(date(2026, 12, 16))["dispatch"])
