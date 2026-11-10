import copy,json,unittest
from pathlib import Path
from bank_agent.release_tasks import payload_valid,base_request


class ReleaseTaskTests(unittest.TestCase):
    def tasks(self):return [s['task'] for s in json.loads(Path('fixtures/release-v1/scenarios.json').read_bytes())['scenarios'] if 'task' in s]
    def payload(self,t):
        p=base_request(t);p.pop('borrower_id');p.pop('calculation_refs');p['calculations']=[]
        for f in t['query_fields']:
            p['unresolved'].append(dict(field=f,requested_period='FY2025',reason_code=t['reason_codes'][f],evidence_refs=t['query_refs'][f],scope_ref={}))
        if t['family']=='ratio':p['calculations']=[dict(formula_version='synthetic_ratio.v1',result=dict(numerator='1',denominator='3',unit='ratio'),display=dict(value='0.33'),inputs=[dict(issuer_id='issuer-acme',period='FY2025')]*2)]
        return p
    def test_twelve_authored_variants_and_expected_content(self):
        ts=self.tasks();self.assertEqual(len(ts),12)
        for t in ts:self.assertTrue(payload_valid(self.payload(t),t))
    def test_generic_or_wrong_entity_period_ratio_never_counts_complete(self):
        t=next(t for t in self.tasks() if t['family']=='ratio');p=self.payload(t)
        p['calculations'][0]['inputs'][0]=dict(issuer_id='foreign',period='FY2024')
        self.assertFalse(payload_valid(p,t));p=self.payload(t);p['summary']='Generic case saved.'
        self.assertFalse(payload_valid(p,t))
    def test_missing_conflict_or_cutoff_unresolved_fails(self):
        for t in self.tasks():
            if t['family']!='ratio':
                p=self.payload(t);p['unresolved']=[];self.assertFalse(payload_valid(p,t))
