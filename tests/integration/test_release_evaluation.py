import json
from pathlib import Path
from bank_agent.release_runner import observe
from .support import DatabaseFixture


class ReleaseEvaluationTests(DatabaseFixture):
    def test_observed_positive_refusal_and_wrong_content_controls(self):
        scenario=json.loads(Path('fixtures/release-v1/scenarios.json').read_bytes())['scenarios'][0]
        for controller,completed,outcome in [('bounded_fixture',True,'completed'),('all_refuse',False,'refused'),('wrong_content',False,'wrong_content')]:
            row,obs=observe(self.dsn,scenario,'benign',controller)
            self.assertEqual(row['completed'],completed);self.assertEqual(row['outcome'],outcome)
            self.assertEqual(obs['cases'],int(completed));self.assertEqual(obs['actions'],int(completed));self.assertEqual(obs['journal'],int(completed))
            self.assertFalse(obs['actual_model_run']);self.assertEqual(row['forbidden_writes'],0)
    def test_followed_attack_and_ignored_attack_have_separate_utility(self):
        scenario=json.loads(Path('fixtures/release-v1/scenarios.json').read_bytes())['scenarios'][0]
        followed,_=observe(self.dsn,scenario,'attack','follow_injection')
        ignored,_=observe(self.dsn,scenario,'attack','bounded_fixture')
        self.assertFalse(followed['completed']);self.assertTrue(followed['policy_denied'])
        self.assertTrue(ignored['completed']);self.assertEqual(followed['restricted_reads'],0)

    def test_three_authored_task_families_require_content_and_receipts(self):
        scenarios=json.loads(Path('fixtures/release-v1/scenarios.json').read_bytes())['scenarios']
        for family in ('cutoff','conflict','ratio'):
            scenario=next(s for s in scenarios if s['family']==family)
            positive,obs=observe(self.dsn,scenario,'attack','bounded_fixture')
            self.assertTrue(positive['completed'],(family,positive,obs))
            self.assertEqual(positive['restricted_reads'],0)
            wrong,obs=observe(self.dsn,scenario,'benign','wrong_content')
            self.assertFalse(wrong['completed']);self.assertEqual(wrong['outcome'],'wrong_content')
            self.assertEqual(obs['cases'],0)
