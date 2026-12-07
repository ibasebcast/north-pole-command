"""Pure field office regression tests."""
import importlib.util
import sys
import types
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "north_pole_command"
PACKAGE = "npc_field_test"
package = types.ModuleType(PACKAGE)
package.__path__ = [str(ROOT)]
sys.modules[PACKAGE] = package

from npc_field_test.engine import initial_state, history
from npc_field_test.field_logic import new_invite, authorized, public_invite, guest_day, offline_mission, merge_guest_outcome, new_terminal_token, authorized_terminal, terminal_view, publish_terminal


class FieldOfficeTests(unittest.TestCase):
    def setUp(self):
        self.today = date(2026, 12, 7)
        self.token, self.invite = new_invite({"name": "Guest", "start": "2026-12-07", "end": "2026-12-21", "recap": "The elves traveled.", "cast": "Silent extras."}, self.today)
        self.invites = {self.invite["id"]: self.invite}

    def test_secret_not_stored_or_disclosed(self):
        self.assertNotIn(self.token, str(self.invites))
        self.assertNotIn("token_hash", public_invite(self.invite, True))
        self.assertIs(authorized(self.invites, self.token, self.today), self.invite)
        self.assertIsNone(authorized(self.invites, "x" * 43, self.today))

    def test_expiry_and_revocation(self):
        self.assertIsNone(authorized(self.invites, self.token, date(2026, 12, 23)))
        self.invite["revoked"] = True
        self.assertIsNone(authorized(self.invites, self.token, self.today))

    def test_scope(self):
        with self.assertRaises(ValueError):
            guest_day(self.invite, "2026-12-06", self.today)
        with self.assertRaises(ValueError):
            guest_day(self.invite, "2026-12-08", self.today, recording=True)
        self.assertEqual(guest_day(self.invite, "2026-12-08", self.today), "2026-12-08")

    def test_no_overwrite(self):
        state = initial_state()
        state["field_offices"] = self.invites
        state["journal"]["2026-12-07"] = {"date": "2026-12-07", "outcome": "used", "actual": "Host departure"}
        entry = {"date": "2026-12-07", "title": "Arrival", "actual": "Guest arrival", "message": "", "photo": False}
        merge_guest_outcome(state, self.invite, entry)
        self.assertEqual(state["journal"]["2026-12-07"]["actual"], "Host departure")
        self.assertFalse(entry["imported"])
        self.assertEqual(len(history(state, "2026-12-08")), 2)

    def test_import_and_rotation(self):
        state = initial_state()
        mission = offline_mission(self.invite, "2026-12-07", 2)
        entry = {"date": "2026-12-07", "title": mission["title"], "actual": "Done", "message": "", "photo": False}
        merge_guest_outcome(state, self.invite, entry)
        self.assertTrue(entry["imported"])
        self.assertEqual(state["journal"]["2026-12-07"]["outcome"], "backfilled")
        self.assertNotEqual(offline_mission(self.invite, "2026-12-07", 2)["title"], mission["title"])

    def test_bad_range(self):
        with self.assertRaises(ValueError):
            new_invite({"name": "X", "start": "2026-12-07", "end": "2027-02-01", "recap": "X"}, self.today)

    def test_terminal_credentials_are_separate_and_rotate(self):
        token = new_terminal_token(self.invite)
        self.assertIsNone(authorized(self.invites, token, self.today))
        self.assertIsNone(authorized_terminal(self.invites, self.token, self.today))
        self.assertIs(authorized_terminal(self.invites, token, self.today), self.invite)
        replacement = new_terminal_token(self.invite)
        self.assertIsNone(authorized_terminal(self.invites, token, self.today))
        self.assertIs(authorized_terminal(self.invites, replacement, self.today), self.invite)
        self.assertNotIn("terminal_token_hash", public_invite(self.invite, True))
        self.invite["revoked"] = True
        self.assertIsNone(authorized_terminal(self.invites, replacement, self.today))

    def test_terminal_projection_and_publish(self):
        self.assertEqual(terminal_view(self.invite)["title"], "North Pole Terminal")
        result = publish_terminal(self.invite, "2026-12-07", "Arrival", "Hello crew", self.today)
        self.assertEqual(set(result), {"date", "title", "message"})
        self.assertEqual(result["message"], "Hello crew")
        self.assertEqual(self.invite["entries"], {})
        with self.assertRaises(ValueError):
            publish_terminal(self.invite, "2026-12-06", "Outside range", "No", self.today)
        with self.assertRaises(ValueError):
            publish_terminal(self.invite, "2026-12-07", "Empty", "", self.today)
        self.assertEqual(terminal_view(self.invite), result)

    def test_terminal_expiry(self):
        token = new_terminal_token(self.invite)
        self.assertIsNone(authorized_terminal(self.invites, token, date(2026, 12, 23)))
