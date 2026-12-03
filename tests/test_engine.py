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

class CreativeTests(unittest.TestCase):
    def setUp(self):
        self.state = e.initial_state()
    def test_repair_story_changes_the_actual_scene(self):
        e.record_outcome(self.state, '2026-12-03', 'backfilled', 'The elves replaced lights on the sleigh and reindeer decorations.')
        mission = e.generate(self.state, '2026-12-04')
        self.assertEqual(mission['title'], 'Sleigh safety inspection')
        self.assertIn('unplugged', mission['setup'])
        self.assertNotEqual(mission['prop_body'], mission['message'])
    def test_regeneration_changes_draft(self):
        row = e.journal_entry(self.state, '2026-12-04')
        row['suggestion'] = e.generate(self.state, '2026-12-04')
        self.assertNotEqual(row['suggestion']['title'], e.generate(self.state, '2026-12-04')['title'])
    def test_future_elf_excluded(self):
        e.save_profile(self.state, 'elves', {'name':'Future elf','date':'2026-12-05'})
        e.save_profile(self.state, 'elves', {'name':'Present elf','date':'2026-12-04'})
        mission = e.generate(self.state, '2026-12-04')
        self.assertIn('Present elf', mission['message'])
        self.assertNotIn('Future elf', mission['message'])
    def test_ai_privacy_default(self):
        e.save_profile(self.state, 'family', {'name':'Private profile'})
        e.record_outcome(self.state, '2026-12-03', 'backfilled', 'Private journal')
        prompt = e.ai_instructions(e.ai_context(self.state, '2026-12-04'))
        self.assertNotIn('Private profile', prompt)
        self.assertNotIn('Private journal', prompt)
    def test_ai_context_actual_not_drafts(self):
        self.state['settings']['share_context'] = True
        row = e.journal_entry(self.state, '2026-12-03')
        row['suggestion'] = {'title':'Unused draft','setup':'Unused setup'}
        e.record_outcome(self.state, '2026-12-03','replaced','Actual scene','Follow up tomorrow')
        e.save_profile(self.state,'events',{'name':'Upcoming concert','date':'2026-12-05'})
        e.save_profile(self.state,'events',{'name':'Past concert','date':'2026-12-02'})
        c = e.ai_context(self.state, '2026-12-04', emergency=True)
        self.assertEqual(c['actual_history'][0]['actual'],'Actual scene')
        self.assertEqual(c['actual_history'][0]['notes'],'Follow up tomorrow')
        self.assertEqual(c['max_setup_minutes'],5)
        self.assertEqual([x['name'] for x in c['upcoming_events']],['Upcoming concert'])
        self.assertNotIn('Unused setup',json.dumps(c))
    def test_ai_response_requires_complete_prop(self):
        fields = {key:'Example content' for key in e.MISSION_FIELDS}
        self.assertEqual(e.parse_ai_mission({'data':fields})['source'],'ai')
        self.assertEqual(e.parse_ai_mission({'data':json.dumps(fields)}, True)['minutes'],5)
        del fields['prop_body']
        with self.assertRaises(ValueError): e.parse_ai_mission({'data':fields})
    def test_ai_previous_draft_avoidance(self):
        self.state['settings']['share_context'] = True
        row = e.journal_entry(self.state, '2026-12-04')
        row['suggestion'] = {'title':'First idea'}
        row['previous_suggestions'] = [{'title':'Earlier idea'}]
        self.assertEqual(e.ai_context(self.state,'2026-12-04')['rejected_or_previous_drafts'],['Earlier idea','First idea'])

if __name__=='__main__': unittest.main()
