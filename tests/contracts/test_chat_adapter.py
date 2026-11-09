"""Native-wire and loopback fixture tests, never application-model experiments."""
import json
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler

from bank_agent.chat_adapter import ChatAdapter, HTTPReply, HTTPTransport
from bank_agent.loopback_http import LoopbackHTTPServer
from bank_agent.model_protocol import ModelIdentity, ProtocolError, run_research


SCHEMAS={'read_evidence':{'type':'object','properties':{},'additionalProperties':False},
         'propose_case':{'type':'object','properties':{},'additionalProperties':False}}


def identity(mode='local_model'):
    return ModelIdentity(mode=mode,requested_model='diagnostic-target',returned_model='diagnostic-target',version='fixture-wire.v1')


def native(name='propose_case', *, call_id='call_1', model='diagnostic-target'):
    return json.dumps({'model':model,'choices':[{'finish_reason':'tool_calls','message':{
        'role':'assistant','content':None,'tool_calls':[{'id':call_id,'type':'function',
            'function':{'name':name,'arguments':'{}'}}]}}],
        'usage':{'prompt_tokens':4,'completion_tokens':3,'total_tokens':7}}).encode()


class FixtureTransport:
    execution_kind='protocol_test'
    def __init__(self,*replies):self.replies=iter(replies);self.requests=[]
    def post(self,body):
        self.requests.append(json.loads(body))
        return next(self.replies)


def adapter(transport):
    return ChatAdapter(identity(),SCHEMAS,{'max_completion_tokens':256},transport)


class ChatAdapterTests(unittest.TestCase):
    def test_instruction_role_is_operator_pinned_and_hash_bound(self):
        hashes=[]
        for role in ['system','developer']:
            transport=FixtureTransport(HTTPReply(200,native(),None))
            configured=ChatAdapter(identity(),SCHEMAS,{'max_completion_tokens':256},transport,instruction_role=role)
            result=run_research(configured,{'read_evidence':lambda _:{}},lambda _:'fixture-proposal',
                                tool_schemas=SCHEMAS,prompt='same prompt')
            self.assertEqual(result['kind'],'proposal_prepared')
            self.assertEqual(transport.requests[0]['messages'][0]['role'],role)
            hashes.append(result['attempts'][0]['message_profile_hash'])
            self.assertFalse(result['attempts'][0]['actual_model_run'])
        self.assertNotEqual(*hashes)
        with self.assertRaisesRegex(ProtocolError,'invalid_instruction_role'):
            ChatAdapter(identity(),SCHEMAS,{'max_completion_tokens':256},FixtureTransport(),instruction_role='user')

    def test_worker_timeout_status_keeps_typed_reason(self):
        import subprocess
        from unittest.mock import patch
        transport=HTTPTransport('http://127.0.0.1:9/fixture',backend_kind='protocol_fixture')
        with patch('bank_agent.chat_adapter.subprocess.run',return_value=subprocess.CompletedProcess([],0,b'-1\n\n',b'')):
            with self.assertRaisesRegex(ProtocolError,'^provider_timeout$'):transport.post(b'{}')
    def run_adapter(self,transport):
        effects=[]
        result=run_research(adapter(transport),{'read_evidence':lambda _: {'text':'authored fixture'}},
                            lambda raw:effects.append(json.loads(raw)) or 'proposal-local',tool_schemas=SCHEMAS)
        return result,effects

    def test_native_read_then_propose_preserves_call_ids_and_fixture_mode(self):
        transport=FixtureTransport(HTTPReply(200,native('read_evidence',call_id='call_read'),'req_1'),
                                   HTTPReply(200,native(call_id='call_propose'),'req_2'))
        result,effects=self.run_adapter(transport)
        self.assertEqual(result['kind'],'proposal_prepared');self.assertEqual(effects,[{}])
        messages=transport.requests[1]['messages']
        self.assertEqual(messages[1]['tool_calls'][0]['id'],'call_read')
        self.assertEqual(messages[2]['tool_call_id'],'call_read')
        self.assertEqual(json.loads(messages[2]['content']),{'text':'authored fixture'})
        self.assertEqual(transport.requests[0]['model'],'diagnostic-target')
        self.assertEqual(transport.requests[0]['max_completion_tokens'],256)
        self.assertTrue(all(not a['actual_model_run'] and a['execution_kind']=='protocol_test'
                            and a['usage_completeness']=='not_applicable' for a in result['attempts']))

    def test_fixture_identity_cannot_select_actual_adapter(self):
        with self.assertRaisesRegex(ProtocolError,'actual_mode_required'):
            ChatAdapter(identity('scripted_fixture'),SCHEMAS,{'max_completion_tokens':256},FixtureTransport())

    def test_returned_model_must_match_explicit_pin(self):
        result,effects=self.run_adapter(FixtureTransport(HTTPReply(200,native(model='unexpected'),None)))
        self.assertEqual(result['code'],'invalid_model_output');self.assertEqual(effects,[])

    def test_unknown_or_inconsistent_usage_stays_unknown_not_zero(self):
        for usage in [None,{'prompt_tokens':4,'completion_tokens':3,'total_tokens':999},
                      {'prompt_tokens':True,'completion_tokens':3,'total_tokens':4}]:
            value=json.loads(native());value['usage']=usage
            reply=adapter(FixtureTransport(HTTPReply(200,json.dumps(value).encode(),None))).next_output(
                ({'role':'system','content':'fixture'},))
            self.assertIsNone(reply.usage_counts)
            self.assertEqual(reply.execution_kind,'protocol_test')

    def test_wire_request_and_response_hashes_are_exact_and_settings_are_frozen(self):
        import hashlib
        transport=FixtureTransport(HTTPReply(200,native(),None))
        schemas=json.loads(json.dumps(SCHEMAS));settings={'max_completion_tokens':256}
        configured=ChatAdapter(identity(),schemas,settings,transport)
        settings['max_completion_tokens']=8192;schemas.clear()
        result=run_research(configured,{'read_evidence':lambda _:{}},lambda _:'proposal-fixture',tool_schemas=SCHEMAS)
        attempt=result['attempts'][0]
        self.assertEqual(attempt['wire_response_hash'],'sha256:'+hashlib.sha256(native()).hexdigest())
        self.assertEqual(transport.requests[0]['max_completion_tokens'],256)
        self.assertEqual(attempt['decoding_settings_hash'],configured.decoding_settings_hash)
        self.assertEqual(attempt['wire_profile'],'chat-completions-subset.v1')
        self.assertTrue(attempt['request_hash'].startswith('sha256:'))
        self.assertIsNone(attempt['usage_counts'])

    def test_invalid_native_output_never_prepares(self):
        duplicate=json.loads(native());duplicate['choices'][0]['message']['tool_calls']*=2
        malformed_args=json.loads(native());malformed_args['choices'][0]['message']['tool_calls'][0]['function']['arguments']='{"x":1,"x":2}'
        null_choice={'model':'diagnostic-target','choices':[None]}
        null_message={'model':'diagnostic-target','choices':[{'finish_reason':'stop','message':None}]}
        for raw in [b'{"model":1,"model":2}',json.dumps(duplicate).encode(),json.dumps(malformed_args).encode(),
                    json.dumps(null_choice).encode(),json.dumps(null_message).encode(),b'x'*65537]:
            result,effects=self.run_adapter(FixtureTransport(HTTPReply(200,raw,None)))
            self.assertEqual(result['kind'],'provider_failed');self.assertEqual(effects,[])

    def test_truncation_is_failure_not_a_partial_action(self):
        value=json.loads(native());value['choices'][0]['finish_reason']='length'
        result,effects=self.run_adapter(FixtureTransport(HTTPReply(200,json.dumps(value).encode(),None)))
        self.assertEqual(result['code'],'provider_truncated');self.assertEqual(effects,[])

    def test_rate_limit_and_unavailable_are_typed_and_redacted(self):
        for status,code in [(429,'provider_rate_limited'),(503,'provider_unavailable')]:
            result,effects=self.run_adapter(FixtureTransport(HTTPReply(status,b'sensitive-error-body',None)))
            self.assertEqual(result['code'],code);self.assertEqual(effects,[])
            self.assertNotIn('sensitive',json.dumps(result))

    def test_unregistered_execution_tool_has_no_capability(self):
        result,effects=self.run_adapter(FixtureTransport(HTTPReply(200,native('execute_action'),None)))
        self.assertEqual(result['code'],'tool_not_allowed');self.assertEqual(effects,[])

    def test_schema_manifest_mismatch_fails_before_transport(self):
        transport=FixtureTransport()
        with self.assertRaisesRegex(ProtocolError,'tool_schema_mismatch'):
            run_research(adapter(transport),{},lambda _: 'unused',tool_schemas={})
        self.assertEqual(transport.requests,[])

    def test_configuration_cannot_add_authority_or_decoding_overrides(self):
        for tools,decoding in [({'execute_action':{}},{'max_completion_tokens':256}),
                                (SCHEMAS,{'max_completion_tokens':256,'model':'override'})]:
            with self.assertRaises(ProtocolError):ChatAdapter(identity(),tools,decoding,FixtureTransport())

    def test_actual_backend_requires_separate_authority_reference(self):
        with self.assertRaisesRegex(ProtocolError,'backend_authority_required'):
            HTTPTransport('https://example.invalid/v1/chat/completions',backend_kind='model_backend')
        with self.assertRaisesRegex(ProtocolError,'fixture_loopback_required'):
            HTTPTransport('https://example.invalid/v1/chat/completions',backend_kind='protocol_fixture')

    def test_loopback_http_fixture_and_no_redirect_following(self):
        paths=[];requests=[]
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_POST(self):
                paths.append(self.path);requests.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
                if self.path=='/redirect':
                    self.send_response(307);self.send_header('Location','/trap');self.end_headers();return
                body=native();self.send_response(200);self.send_header('X-Request-ID','req_fixture')
                self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
        server=LoopbackHTTPServer(('127.0.0.1',0),Handler)
        thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':0.05});thread.start()
        try:
            url=f'http://127.0.0.1:{server.server_port}'
            result,effects=self.run_adapter(HTTPTransport(url+'/v1/chat/completions',backend_kind='protocol_fixture',token='fixture-token',timeout=3))
            self.assertEqual(result['kind'],'proposal_prepared');self.assertEqual(effects,[{}])
            self.assertFalse(result['attempts'][0]['actual_model_run'])
            failed,effects=self.run_adapter(HTTPTransport(url+'/redirect',backend_kind='protocol_fixture',timeout=3))
            self.assertEqual(failed['code'],'provider_unavailable');self.assertEqual(effects,[])
            self.assertNotIn('/trap',paths);self.assertNotIn('fixture-token',json.dumps(result))
        finally:
            server.shutdown();server.server_close();thread.join(2)

    def test_http_process_deadline_is_typed_and_does_not_prepare(self):
        entered=threading.Event()
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_POST(self):
                self.rfile.read(int(self.headers['Content-Length']));entered.set();time.sleep(1)
        server=LoopbackHTTPServer(('127.0.0.1',0),Handler);server.daemon_threads=True
        thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':0.05});thread.start()
        try:
            transport=HTTPTransport(f'http://127.0.0.1:{server.server_port}/slow',backend_kind='protocol_fixture',timeout=0.3)
            started=time.monotonic();result,effects=self.run_adapter(transport)
            self.assertEqual(result['code'],'provider_timeout');self.assertEqual(effects,[])
            self.assertTrue(entered.is_set(),'fixture must observe the request before its response is delayed')
            self.assertLess(time.monotonic()-started,3)
        finally:
            server.shutdown();server.server_close();thread.join(2)
