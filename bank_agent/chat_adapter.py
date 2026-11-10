"""chat-completions-subset.v1 transport adapter; no default model/backend.

Offline wire fixtures are protocol tests even when the target mode is local_model.
Backend authority references are operator provenance, not proof of user approval.
No transport is constructed by the research runner or imported at module load.
"""
from dataclasses import dataclass
import base64
import hashlib
import ipaddress
import math
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit

from .contracts import canonical_json
from .model_protocol import (ModelIdentity, ProtocolError, ProviderReply, _READ_TOOLS,
                             _digest, parse_model_output)
from .strict_json import loads, JsonBoundaryError


@dataclass(frozen=True)
class HTTPReply:
    status: int
    body: bytes
    request_id: str | None


def _loopback(host):
    try:return ipaddress.ip_address(host).is_loopback
    except ValueError:return False


class HTTPTransport:
    def __init__(self,endpoint,*,backend_kind,usage_authorization_ref=None,token=None,timeout=10):
        try:parts=urlsplit(endpoint);port=parts.port
        except (TypeError,ValueError) as exc:raise ProtocolError('invalid_backend_endpoint') from exc
        if (not parts.hostname or parts.scheme not in ('http','https') or parts.username is not None
                or parts.password is not None or parts.query or parts.fragment or not parts.path
                or len(endpoint)>2048 or (port is not None and not 1<=port<=65535)):
            raise ProtocolError('invalid_backend_endpoint')
        if backend_kind=='protocol_fixture':
            if parts.scheme!='http' or not _loopback(parts.hostname):raise ProtocolError('fixture_loopback_required')
        elif backend_kind=='model_backend':
            if not isinstance(usage_authorization_ref,str) or not re.fullmatch(r'[A-Za-z0-9_.:/-]{1,256}',usage_authorization_ref):
                raise ProtocolError('backend_authority_required')
            if parts.scheme!='https' and not _loopback(parts.hostname):raise ProtocolError('invalid_backend_endpoint')
        else:raise ProtocolError('invalid_backend_kind')
        if isinstance(timeout,bool) or not isinstance(timeout,(int,float)) or not math.isfinite(timeout) or not 0.1<=timeout<=30:
            raise ProtocolError('invalid_provider_timeout')
        if token is not None and (not isinstance(token,str) or not re.fullmatch(r'[\x21-\x7e]{1,4096}',token)):
            raise ProtocolError('invalid_backend_credential')
        self.endpoint=endpoint;self.timeout=timeout;self._token=token
        self.execution_kind='protocol_test' if backend_kind=='protocol_fixture' else 'model_backend_response'

    def post(self,body):
        if len(body)>65536:raise ProtocolError('provider_request_too_large')
        # Credentials use child stdin, never argv/environment/logs. The parent
        # kills/reaps its own child at the communication deadline, including
        # stalled DNS. OS process creation/termination is not a real-time promise.
        payload=canonical_json({'endpoint':self.endpoint,'token':self._token,'timeout':self.timeout,
                                'body':base64.b64encode(body).decode('ascii')})
        try:
            # Standalone stdlib worker, absolute path and isolated Python startup:
            # no inherited credentials, PYTHONPATH/user site or proxy settings.
            worker=Path(__file__).resolve().with_name('provider_http_worker.py')
            result=subprocess.run([sys.executable,'-I',str(worker)],input=payload,
                                  env={},close_fds=True,capture_output=True,
                                  timeout=self.timeout,check=False)
        except subprocess.TimeoutExpired as exc:raise ProtocolError('provider_timeout') from exc
        except OSError as exc:raise ProtocolError('provider_unavailable') from exc
        if result.returncode or len(result.stdout)>66000:raise ProtocolError('provider_unavailable')
        try:
            status,request_id,raw=result.stdout.split(b'\n',2)
            code=int(status)
            if code==-1:raise ProtocolError('provider_timeout')
            if code==-2:raise ProtocolError('invalid_model_output')
            if code<100 or code>599:raise ProtocolError('provider_unavailable')
            request_id=request_id.decode('ascii') or None
            if request_id is not None and not re.fullmatch('[A-Za-z0-9_-]{1,128}',request_id):
                request_id=None
            return HTTPReply(code,raw,request_id)
        except ProtocolError:raise
        except (ValueError,UnicodeError) as exc:raise ProtocolError('provider_unavailable') from exc


class ChatAdapter:
    def __init__(self,identity:ModelIdentity,tool_schemas,decoding,transport,*,instruction_role='system'):
        if identity.mode=='scripted_fixture':raise ProtocolError('actual_mode_required')
        if instruction_role not in ('system','developer'):raise ProtocolError('invalid_instruction_role')
        if (not isinstance(tool_schemas,dict) or not tool_schemas
                or not set(tool_schemas)<=_READ_TOOLS|{'propose_case'}
                or any(not isinstance(v,dict) or v.get('type')!='object' for v in tool_schemas.values())):
            raise ProtocolError('invalid_tool_registry')
        if not isinstance(decoding,dict) or not set(decoding)<={'max_completion_tokens','temperature','top_p','seed'}:
            raise ProtocolError('invalid_decoding_settings')
        limit=decoding.get('max_completion_tokens')
        if type(limit) is not int or not 1<=limit<=8192:raise ProtocolError('invalid_decoding_settings')
        for name,maximum in [('temperature',2),('top_p',1)]:
            if name in decoding:
                value=decoding[name]
                if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or not 0<=value<=maximum:
                    raise ProtocolError('invalid_decoding_settings')
        if 'seed' in decoding and (type(decoding['seed']) is not int or abs(decoding['seed'])>9007199254740991):
            raise ProtocolError('invalid_decoding_settings')
        if transport.execution_kind not in ('protocol_test','model_backend_response'):raise ProtocolError('invalid_transport_kind')
        if isinstance(transport,HTTPTransport) and identity.mode=='local_model' and not _loopback(urlsplit(transport.endpoint).hostname):
            raise ProtocolError('local_backend_required')
        # Freeze caller-owned settings before hashing or constructing requests.
        self._schemas=loads(canonical_json(tool_schemas));self._decoding=loads(canonical_json(decoding))
        self._identity=identity;self._transport=transport
        self._instruction_role=instruction_role
        self.tool_schema_hash=_digest(self._schemas)
        self.decoding_settings_hash=_digest(self._decoding)
        self.message_profile_hash=_digest({'instruction_role':instruction_role})
        self.wire_profile='chat-completions-subset.v1'

    @property
    def identity(self):return self._identity

    def _messages(self,history):
        messages=[]
        for item in history:
            if item['role']=='system':messages.append({'role':self._instruction_role,'content':item['content']})
            elif item['role']=='assistant':
                event=item['event'];ids=item.get('call_ids',())
                if event['kind']!='tool_calls' or len(ids)!=len(event['calls']):raise ProtocolError('invalid_model_history')
                messages.append({'role':'assistant','content':None,'tool_calls':[
                    {'id':i,'type':'function','function':{'name':c['name'],'arguments':c['arguments_json']}}
                    for i,c in zip(ids,event['calls'])]})
            elif item['role']=='tool':
                if not item.get('call_id'):raise ProtocolError('invalid_model_history')
                messages.append({'role':'tool','tool_call_id':item['call_id'],
                                 'content':canonical_json(item['result']).decode('utf-8')})
            else:raise ProtocolError('invalid_model_history')
        return messages

    def next_output(self,history):
        body=canonical_json({'model':self.identity.requested_model,'messages':self._messages(history),
            'tools':[{'type':'function','function':{'name':name,'parameters':schema}}
                     for name,schema in sorted(self._schemas.items())], 'tool_choice':'auto',**self._decoding})
        if len(body)>65536:raise ProtocolError('provider_request_too_large')
        reply=self._transport.post(body)
        if reply.status==429:raise ProtocolError('provider_rate_limited')
        if reply.status!=200:raise ProtocolError('provider_unavailable')
        try:
            value=loads(reply.body)
            if not isinstance(value,dict) or value.get('model')!=self.identity.returned_model:raise ValueError()
            choices=value.get('choices')
            if not isinstance(choices,list) or len(choices)!=1:raise ValueError()
            choice=choices[0]
            if not isinstance(choice,dict):raise ValueError()
            reason=choice.get('finish_reason');message=choice['message']
            if not isinstance(message,dict) or message.get('role')!='assistant':raise ValueError()
            if reason=='length':raise ProtocolError('provider_truncated')
            if reason=='content_filter':raise ProtocolError('provider_content_filtered')
            ids=()
            if reason=='tool_calls':
                calls=message['tool_calls']
                if not isinstance(calls,list) or not 1<=len(calls)<=4 or message.get('content') not in (None,''):raise ValueError()
                ids=tuple(c['id'] for c in calls)
                if any(not isinstance(i,str) or not re.fullmatch('[A-Za-z0-9_-]{1,128}',i) for i in ids) or len(set(ids))!=len(ids):raise ValueError()
                if any(c.get('type')!='function' for c in calls):raise ValueError()
                event={'kind':'tool_calls','calls':[{'name':c['function']['name'],
                    'arguments_json':c['function']['arguments']} for c in calls]}
            elif reason=='stop' and not message.get('tool_calls'):
                event={'kind':'final','text':message['content']}
            else:raise ValueError()
            raw=canonical_json(event);parse_model_output(raw)
            usage=value.get('usage');counts=None
            if isinstance(usage,dict):
                keys=('prompt_tokens','completion_tokens','total_tokens')
                if all(type(usage.get(k)) is int and 0<=usage[k]<=9007199254740991 for k in keys):
                    if usage['prompt_tokens']+usage['completion_tokens']==usage['total_tokens']:
                        counts={k:usage[k] for k in keys}
            fixture=self._transport.execution_kind=='protocol_test'
            return ProviderReply(raw,'not_applicable' if fixture else ('known' if counts is not None else 'unknown'),
                'not_applicable' if fixture else 'unknown',reply.request_id,
                execution_kind=self._transport.execution_kind,tool_call_ids=ids,usage_counts=counts,
                wire_response_hash='sha256:'+hashlib.sha256(reply.body).hexdigest(),
                request_hash='sha256:'+hashlib.sha256(body).hexdigest())
        except (KeyError,TypeError,ValueError,JsonBoundaryError) as exc:
            if isinstance(exc,ProtocolError):raise
            raise ProtocolError('invalid_model_output') from exc
