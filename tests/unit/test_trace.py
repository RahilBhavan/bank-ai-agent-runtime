import hashlib,json,unittest
from unittest.mock import patch
from bank_agent.contracts import canonical_json
from bank_agent.trace import safe_summary,playback


class TraceTests(unittest.TestCase):
    def test_allowlist_excludes_canaries_and_marks_unknown_values(self):
        canary='RESTRICTED_TRACE_CANARY'
        result={'kind':'denied','code':canary,'headers':{'Authorization':canary},'chain_of_thought':canary,
                'attempts':[{'model':{'mode':'scripted_fixture','requested_model':canary},
                'actual_model_run':True,'execution_kind':'scripted_fixture','provider_request_id':canary,'output_hash':canary}]}
        value=safe_summary(result)
        self.assertNotIn(canary,json.dumps(value));self.assertEqual(value['code'],'redacted_or_unavailable')
        self.assertFalse(value['attempts'][0]['actual_model_run'])

    def test_recorded_playback_never_constructs_network_or_database_adapter(self):
        args={'artifact_id':'doc-a','span_id':'s1'}
        def event(name,value):return json.dumps({'kind':'tool_calls','calls':[{'name':name,'arguments_json':json.dumps(value)}]}).encode()
        records=[{'name':'read_evidence','arguments_hash':'sha256:'+hashlib.sha256(canonical_json(args)).hexdigest(),
                  'result':{'body':'Synthetic recording','trust':'untrusted_source'}}]
        schemas={'read_evidence':{'type':'object'},'propose_case':{'type':'object'}}
        with patch('socket.socket',side_effect=AssertionError('network attempted')),patch('psycopg.connect',side_effect=AssertionError('DB attempted')):
            result=playback([event('read_evidence',args),event('propose_case',{})],records,prompt='fixture',tool_schemas=schemas)
        self.assertEqual(result['mode'],'trace_playback');self.assertEqual(result['live_mutation_calls'],0)
        self.assertEqual(result['summary']['kind'],'proposal_prepared')
        self.assertTrue(all(not a['actual_model_run'] for a in result['summary']['attempts']))
        records[0]['arguments_hash']='sha256:'+'0'*64
        self.assertEqual(playback([event('read_evidence',args)],records,prompt='fixture',tool_schemas=schemas)['summary']['kind'],'provider_failed')
