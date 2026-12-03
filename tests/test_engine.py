"""Exercise the journal and mission generator without a Home Assistant runtime."""
import importlib.util
from pathlib import Path
from datetime import date
import unittest
import json

spec = importlib.util.spec_from_file_location('engine', Path(__file__).parents[1] / 'custom_components/north_pole_command/engine.py')
e = importlib.util.module_from_spec(spec)
spec.loader.exec_module(e)

class JournalTests(unittest.TestCase):
    def setUp(self):
        self.state = e.initial_state()
    def test_backfill_and_continuity(self):
        e.record_outcome(self.state,'2026-12-01','backfilled','The crew arrived.')
        self.assertEqual(e.generate(self.state,'2026-12-02')['continuity'],'The crew arrived.')
    def test_used_autofills(self):
        row=e.journal_entry(self.state,'2026-12-02')
        row['suggestion']=e.generate(self.state,'2026-12-02')
        e.record_outcome(self.state,'2026-12-02','used')
        self.assertIn(row['suggestion']['title'],row['actual'])
        self.assertEqual(row['used_suggestion'],row['suggestion'])
    def test_changed_idea_actual_only(self):
        row=e.journal_entry(self.state,'2026-12-02')
        row['suggestion']=e.generate(self.state,'2026-12-02')
        e.record_outcome(self.state,'2026-12-02','replaced','A surprise concert.')
        self.assertEqual(e.generate(self.state,'2026-12-03')['continuity'],'A surprise concert.')
    def test_regenerate_preserves_actual(self):
        row=e.record_outcome(self.state,'2026-12-02','backfilled','A surprise concert.')
        row['suggestion']=e.generate(self.state,'2026-12-02')
        self.assertEqual(row['actual'],'A surprise concert.')
        self.assertEqual(row['outcome'],'backfilled')
    def test_modified_requires_actual(self):
        with self.assertRaises(ValueError): e.record_outcome(self.state,'2026-12-02','modified')
    def test_pending_and_skipped_not_history(self):
        e.record_outcome(self.state,'2026-12-01','skipped','Not home')
        e.journal_entry(self.state,'2026-12-02')
        self.assertEqual(e.history(self.state,'2026-12-03'),[])
    def test_no_future_history(self):
        e.record_outcome(self.state,'2026-12-04','backfilled','Future')
        self.assertEqual(e.history(self.state,'2026-12-03'),[])
    def test_avoid_used_template(self):
        row=e.journal_entry(self.state,'2026-12-02'); row['suggestion']=e.generate(self.state,'2026-12-02')
        e.record_outcome(self.state,'2026-12-02','used')
        self.assertNotEqual(row['suggestion']['title'],e.generate(self.state,'2026-12-03')['title'])
    def test_profile_edit(self):
        x=e.save_profile(self.state,'elves',{'name':'Example elf'})
        e.save_profile(self.state,'elves',{'id':x['id'],'name':'Updated elf'})
        self.assertEqual(len(self.state['elves']),1)
        self.assertEqual(self.state['elves'][0]['name'],'Updated elf')
    def test_emergency(self):
        self.assertEqual(e.generate(self.state,'2026-12-03',True)['minutes'],5)
    def test_prompt(self):
        self.assertEqual(e.generate(self.state,'2026-12-03',prompt='parade')['title'],'Holiday parade')
    def test_bad_date(self):
        with self.assertRaises(ValueError): e.valid_day('2026-02-30')
    def test_countdown(self):
        self.assertEqual(e.christmas_countdown(date(2026,12,25)),0)
        self.assertEqual(e.christmas_countdown(date(2026,12,26)),364)
    def test_serializable(self):
        self.assertEqual(json.loads(json.dumps(self.state)),self.state)
    def test_public_terminal_has_no_journal(self):
        self.assertEqual(set(self.state['terminal']),{'title','message'})

if __name__=='__main__': unittest.main()
