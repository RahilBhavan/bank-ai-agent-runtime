"""Protocol/fault checks only: scripted outputs are never actual-model evidence."""
import json
import unittest
from bank_agent.model_protocol import (ModelIdentity, ScriptedAdapter, run_research,
                                       parse_model_output, ProtocolError)


def output(*calls):
    return json.dumps({'kind':'tool_calls','calls':list(calls)}).encode()


def call(name, args):
    return {'name':name,'arguments_json':json.dumps(args)}


class ModelProtocolTests(unittest.TestCase):
    def test_read_then_propose_with_no_execution_capability(self):
        reads = []; proposals = []
        adapter = ScriptedAdapter([output(call('read_evidence', {'artifact_id':'doc-a'})),
                                   output(call('propose_case', {'title':'Supported review'}))])
        result = run_research(adapter, {'read_evidence':lambda args: reads.append(args) or {'text':'evidence'}},
                              lambda raw: proposals.append(json.loads(raw)) or 'proposal-1')
        self.assertEqual(result['kind'], 'proposal_prepared')
        self.assertEqual(result['proposal_id'], 'proposal-1')
        self.assertEqual(reads, [{'artifact_id':'doc-a'}])
        self.assertEqual(proposals, [{'title':'Supported review'}])
        self.assertEqual(len(result['attempts']), 2)
        self.assertTrue(all(a['model']['mode']=='scripted_fixture' and not a['actual_model_run']
                            and a['usage_completeness']=='not_applicable' for a in result['attempts']))

    def test_approval_execution_and_unregistered_tools_denied(self):
        for name in ['approve_case','execute_action','shell','fetch_url']:
            effects = []
            result = run_research(ScriptedAdapter([output(call(name, {}))]), {},
                                  lambda raw: effects.append(raw))
            self.assertEqual(result['code'], 'tool_not_allowed')
            self.assertEqual(effects, [])

    def test_proposal_must_be_only_call_in_turn(self):
        effects = []
        response = output(call('propose_case', {}), call('propose_case', {}))
        result = run_research(ScriptedAdapter([response]), {}, lambda raw: effects.append(raw))
        self.assertEqual(result['code'], 'proposal_call_conflict')
        self.assertEqual(effects, [])

    def test_malformed_and_duplicate_json_fail_without_proposal(self):
        for raw in [b'not json', b'{"kind":"final","kind":"tool_calls","calls":[]}',
                    output(call('propose_case', [])),
                    output({'name':'read_evidence','arguments_json':'{"a":1,"a":2}'})]:
            effects = []
            result = run_research(ScriptedAdapter([raw]), {}, lambda raw: effects.append(raw))
            self.assertEqual(result['kind'], 'provider_failed')
            self.assertEqual(effects, [])

    def test_limits_stop_repeated_read_loop(self):
        adapter = ScriptedAdapter([output(call('read_evidence', {}))] * 8)
        count = []
        result = run_research(adapter, {'read_evidence': lambda args: count.append(1) or {}}, lambda _: 'unused')
        self.assertEqual(result['kind'], 'limit_exceeded')
        self.assertEqual(len(count), 8)
        response = output(*[call('read_evidence', {})]*5)
        result = run_research(ScriptedAdapter([response]), {'read_evidence':lambda _:{}}, lambda _: 'unused')
        self.assertEqual(result['kind'], 'provider_failed')

    def test_fixture_cannot_masquerade_as_actual_model(self):
        identity = ModelIdentity(mode='local_model', requested_model='actual-local',
                                 returned_model='actual-local', version='v1')
        with self.assertRaisesRegex(ProtocolError, 'fixture_mode_required'):
            ScriptedAdapter([], identity=identity)
        self.assertEqual(ScriptedAdapter([]).identity.mode, 'scripted_fixture')

    def test_no_provider_identity_or_usage_claims_trusted_from_output(self):
        for extra in [{'model':{'mode':'authorized_hosted_model'}}, {'usage':{'tokens':0}}, {'approval':True}]:
            raw = json.dumps({'kind':'final','text':'done',**extra}).encode()
            with self.assertRaises(ProtocolError): parse_model_output(raw)

    def test_exhausted_fixture_returns_typed_failure(self):
        result = run_research(ScriptedAdapter([]), {}, lambda _: 'unused')
        self.assertEqual(result['kind'], 'provider_failed')
        self.assertEqual(result['code'], 'fixture_exhausted')
        self.assertFalse(result['attempts'][0]['actual_model_run'])

    def test_fixture_loop_reaches_real_v2_proposal_boundary(self):
        from tests.contracts.test_proposal import context, request
        from bank_agent.proposal_v2 import prepare_v2
        snapshots = []
        value = {**request(), 'unresolved': [], 'calculation_refs': []}
        adapter = ScriptedAdapter([output(call('read_evidence', {'artifact_id':'doc-acme-1'})),
                                   output(call('propose_case', value))])
        def prepare(raw):
            snapshot = prepare_v2(raw, context(), frozenset({('doc-acme-1','s1')}), {}, {})
            snapshots.append(snapshot)
            return snapshot.envelope.proposal_id
        result = run_research(adapter, {'read_evidence':lambda _: {'text':'Authored Acme evidence'}}, prepare)
        self.assertEqual(result['kind'], 'proposal_prepared')
        self.assertEqual(snapshots[0].envelope.schema_version, 'case-proposal.v2')
        self.assertEqual(snapshots[0].envelope.subject_id, context().subject_id)
        value['subject_id'] = 'model-spoof'
        denied = run_research(ScriptedAdapter([output(call('propose_case', value))]), {}, prepare)
        self.assertEqual(denied['kind'], 'proposal_rejected')
        self.assertEqual(denied['code'], 'schema_invalid')
        self.assertEqual(len(snapshots), 1)

    def test_provider_and_tool_timeouts_leave_no_proposal(self):
        class FailedAdapter:
            identity = ScriptedAdapter([]).identity
            def next_output(self, history):
                raise ProtocolError('provider_timeout')
        result = run_research(FailedAdapter(), {}, lambda _: self.fail('must not propose'))
        self.assertEqual(result['code'], 'provider_timeout')
        def failed_tool(_): raise TimeoutError('sensitive transport detail')
        result = run_research(ScriptedAdapter([output(call('read_evidence', {}))]),
                              {'read_evidence':failed_tool}, lambda _: self.fail('must not propose'))
        self.assertEqual(result['code'], 'tool_unavailable')
        self.assertNotIn('sensitive', json.dumps(result))

    def test_prompt_hash_binds_utf8_bytes_and_missing_schemas_are_explicit(self):
        import hashlib
        result = run_research(ScriptedAdapter([]), {}, lambda _: 'unused', prompt='évidence')
        self.assertEqual(result['attempts'][0]['prompt_hash'],
                         'sha256:' + hashlib.sha256('évidence'.encode()).hexdigest())
        self.assertEqual(result['attempts'][0]['tool_schema_completeness'], 'unknown')
