"""Loopback-only synthetic HTTP boundary. No production identity claim."""
from http.server import BaseHTTPRequestHandler
import re
import uuid
import psycopg
from .contracts import ClosedModel, ContractError, Digest, _parse, canonical_json
from .case_service import Worker, ServiceError
from .service_auth import AuthenticationError, SyntheticTokenVerifier
from .loopback_http import LoopbackHTTPServer


class HashRequest(ClosedModel):
    action_hash: Digest


class EmptyRequest(ClosedModel):
    pass


def create_server(service, verifier: SyntheticTokenVerifier, *, host='127.0.0.1', port=0, research_only=False):
    if host!='127.0.0.1':raise ValueError('loopback_sandbox_required')
    if type(research_only) is not bool:raise ValueError('invalid_service_profile')
    class Handler(BaseHTTPRequestHandler):
        # One request per connection avoids ambiguous body reuse/pipelining.
        protocol_version='HTTP/1.0'
        def setup(self):
            super().setup();self.connection.settimeout(5)

        def log_message(self, format, *args):
            pass  # No credentials, paths, query bodies or evidence in access logs.

        def respond(self,status,value):
            raw=canonical_json(value)
            self.send_response(status)
            self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(raw)))
            self.send_header('Cache-Control','no-store')
            self.end_headers();self.wfile.write(raw)

        def header(self):
            values=self.headers.get_all('Authorization',[])
            if len(values)!=1:raise AuthenticationError('invalid_credential')
            return values[0]

        def body(self):
            lengths=self.headers.get_all('Content-Length',[])
            if (self.headers.get('Transfer-Encoding') is not None or len(lengths)!=1
                    or not re.fullmatch('[0-9]{1,6}',lengths[0])):
                raise ContractError('invalid_content_length')
            size=int(lengths[0])
            if size>65536:raise ContractError('body_too_large')
            if self.headers.get_content_type()!='application/json':raise ContractError('invalid_content_type')
            raw=self.rfile.read(size)
            if len(raw)!=size:raise ContractError('incomplete_body')
            return raw

        def dispatch(self):
            path=self.path
            auth=self.header()
            if research_only and (self.command!='POST' or path not in {
                    '/v1/research/begin','/v1/research/query','/v1/research/read',
                    '/v1/research/calculate','/v1/research/list','/v1/proposals'}):
                raise ServiceError('not_found')
            if path.startswith('/v1/research/') and self.command=='POST':
                worker=verifier.worker(auth)
                if path=='/v1/research/begin':
                    _parse(self.body(),EmptyRequest)
                    return service.begin_proposal(worker)
                if path=='/v1/research/query':return service.query_review_facts(worker,self.body())
                if path=='/v1/research/calculate':return service.calculate_metric(worker,self.body())
                if path=='/v1/research/read':return service.read_evidence(worker,self.body())
                if path=='/v1/research/list':return service.list_evidence_spans(worker,self.body())
                raise ServiceError('not_found')
            if path=='/v1/proposals' and self.command=='POST':
                worker=verifier.worker(auth)
                return service.propose(worker,self.body())
            if path=='/v1/runs/cancel' and self.command=='POST':
                worker=verifier.worker(auth);_parse(self.body(),EmptyRequest)
                service.cancel(worker)
                return {'kind':'cancel_requested'}
            match=re.fullmatch(r'/v1/proposals/([A-Za-z][A-Za-z0-9_-]{0,63})(?:/(approve|revoke|execute|status))?',path)
            if match is None:raise ServiceError('not_found')
            proposal_id,operation=match.groups()
            if self.command=='POST' and operation=='approve':
                reviewer=verifier.reviewer(auth);request=_parse(self.body(),HashRequest)
                return service.approve(reviewer,proposal_id,request.action_hash)
            if self.command=='POST' and operation=='revoke':
                reviewer=verifier.reviewer(auth);request=_parse(self.body(),HashRequest)
                return service.revoke_approval(reviewer,proposal_id,request.action_hash)
            if self.command=='POST' and operation=='execute':
                worker=verifier.worker(auth);request=_parse(self.body(),HashRequest)
                return service.execute(worker,proposal_id,request.action_hash)
            if self.command=='GET' and operation=='status':
                return service.status(verifier.worker(auth),proposal_id)
            if self.command=='GET' and operation is None:
                # Reviewer or worker context comes ONLY from the token registry.
                principal=verifier._resolve(auth)
                return service.inspect(principal,proposal_id)
            raise ServiceError('not_found')

        def handle_request(self):
            try:
                result=self.dispatch();self.respond(200,result)
            except AuthenticationError as exc:
                self.respond(403 if str(exc)=='credential_scope_denied' else 401,{'kind':'denied','code':str(exc)})
            except ContractError as exc:
                self.respond(400,{'kind':'invalid','code':str(exc)})
            except ServiceError as exc:
                self.respond(404 if str(exc)=='not_found' else 403,{'kind':'denied','code':str(exc)})
            except psycopg.Error:
                self.respond(503,{'kind':'unknown','code':'outcome_unknown','correlation_id':uuid.uuid4().hex})
            except (TimeoutError,ConnectionError):
                self.close_connection=True

        do_GET=handle_request
        do_POST=handle_request

    server=LoopbackHTTPServer((host,port),Handler)
    server.daemon_threads=True
    return server
