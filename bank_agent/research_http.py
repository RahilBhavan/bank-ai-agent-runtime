"""Trusted synthetic loopback research port. No DB/reviewer/write capability.

No proxy environment, redirects, credential discovery or automatic retries.
The configured loopback server remains trusted; this is not TLS/server identity.
"""
import http.client
import hashlib
import re
import time
from typing import Annotated, Literal
from pydantic import StringConstraints, field_validator, ValidationError
from .contracts import ClosedModel, Identifier, Version, Digest, ActionContext, EvidenceRef, _parse
from .case_service import ServiceError, ReadEvidenceRequest, QueryFactsRequest
from .strict_json import loads, JsonBoundaryError


class EvidenceSpanResponse(ClosedModel):
    kind: Literal['evidence_span']
    trust: Literal['untrusted_source']
    artifact_id: Identifier
    span_id: Identifier
    revision: Version
    available_at: str
    bytes_hash: Digest
    body: Annotated[str, StringConstraints(max_length=65536)]

    @field_validator('available_at')
    @classmethod
    def utc_timestamp(cls,value):return ActionContext.utc_timestamp(value)


class QueryScopeResponse(ClosedModel):
    query_receipt_id: Identifier
    query_receipt_hash: Digest


class QueryFactsResponse(ClosedModel):
    kind: Literal['query_result']
    complete: bool
    evidence_refs: list[EvidenceRef]
    scope_ref: QueryScopeResponse


class ResearchHTTPPort:
    def __init__(self,*,host,port,token,sandbox,timeout=5):
        if (sandbox is not True or host!='127.0.0.1' or type(port) is not int
                or not 1<=port<=65535 or type(timeout) not in (int,float) or not 0.1<=timeout<=10
                or not isinstance(token,str) or not re.fullmatch('[A-Za-z0-9_-]{32,256}',token)):
            raise ValueError('invalid_research_http_configuration')
        self._port=port;self._token=token;self._timeout=timeout

    def _post(self,worker,path,raw):
        if worker is not None:raise ValueError('http_identity_is_server_bound')
        if len(raw)>65536:raise ValueError('request_too_large')
        connection=http.client.HTTPConnection('127.0.0.1',self._port,timeout=self._timeout)
        deadline=time.monotonic()+self._timeout
        try:
            connection.request('POST',path,body=raw,headers={
                'Authorization':'Bearer '+self._token,'Content-Type':'application/json'})
            # Reuse the owned socket to apply the remaining total response budget.
            connection.sock.settimeout(max(0.001,deadline-time.monotonic()))
            response=connection.getresponse()
            chunks=[];size=0
            while True:
                if response.fp is None:break
                remaining=deadline-time.monotonic()
                if remaining<=0:raise TimeoutError()
                # HTTP/1.0 detaches the connection socket; response.fp owns it.
                response.fp.raw._sock.settimeout(remaining)
                chunk=response.read1(min(4096,65537-size))
                if not chunk:break
                chunks.append(chunk);size+=len(chunk)
                if size>65536:raise OSError('invalid_service_response')
            if response.length not in (None,0):raise OSError('incomplete_service_response')
            if response.status in (401,403,404):raise ServiceError('research_access_denied')
            if response.status==400:raise ServiceError('research_input_rejected')
            if response.status!=200:raise OSError('service_unavailable')
            if response.getheader('Content-Type','').split(';')[0]!='application/json':
                raise OSError('invalid_service_response')
            try:value=loads(b''.join(chunks))
            except JsonBoundaryError as exc:raise OSError('invalid_service_response') from exc
            if not isinstance(value,dict):raise OSError('invalid_service_response')
            return value
        except (http.client.HTTPException,OSError) as exc:
            raise OSError('research_transport_unavailable') from exc
        finally:connection.close()

    def begin_proposal(self,worker):return self._post(worker,'/v1/research/begin',b'{}')
    def read_evidence(self,worker,raw):
        request=_parse(raw,ReadEvidenceRequest)
        value=self._post(worker,'/v1/research/read',raw)
        try:
            span=EvidenceSpanResponse.model_validate(value)
            if (span.artifact_id!=request.artifact_id or span.span_id!=request.span_id
                    or span.bytes_hash!='sha256:'+hashlib.sha256(span.body.encode('utf-8')).hexdigest()):
                raise ValueError('invalid_evidence_response')
        except (ValidationError,ValueError):
            # Validation errors may contain source values; suppress their chain.
            raise OSError('invalid_evidence_response') from None
        return value
    def list_evidence_spans(self,worker,raw):return self._post(worker,'/v1/research/list',raw)
    def query_review_facts(self,worker,raw):
        _parse(raw,QueryFactsRequest)
        value=self._post(worker,'/v1/research/query',raw)
        try:QueryFactsResponse.model_validate(value)
        except ValidationError:
            raise OSError('invalid_query_response') from None
        return value
    def calculate_metric(self,worker,raw):return self._post(worker,'/v1/research/calculate',raw)
    def propose(self,worker,raw):
        result=self._post(worker,'/v1/proposals',raw)
        if (result.get('kind')!='proposal_prepared' or not isinstance(result.get('proposal_id'),str)
                or not re.fullmatch('[A-Za-z][A-Za-z0-9_-]{0,63}',result['proposal_id'])):
            raise OSError('invalid_service_response')
        return result
