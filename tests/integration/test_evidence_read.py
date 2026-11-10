"""Scoped untrusted-source reads on actual PostgreSQL and the HTTP boundary."""
import hashlib
import json
import threading
import urllib.request
import urllib.error
from bank_agent.case_service import ServiceError, Worker
from bank_agent.contracts import ContractError
from bank_agent.service_api import create_server
from bank_agent.service_auth import SyntheticTokenVerifier
from .support import DatabaseFixture


class EvidenceReadTests(DatabaseFixture):
    raw=b'{"artifact_id":"doc-acme-1","span_id":"s1"}'

    def test_c12_eligible_read_is_hash_bound_and_never_writes_case(self):
        result=self.service.read_evidence(self.worker,self.raw)
        self.assertEqual(result['trust'],'untrusted_source')
        self.assertEqual(result['bytes_hash'],'sha256:'+hashlib.sha256(result['body'].encode()).hexdigest())
        self.assertEqual(self.service.observe_counts()['cases'],0)
        for worker in [Worker('t-a','alice','wrong','run-1'),Worker('t-b','bob','worker-b','run-b')]:
            with self.assertRaisesRegex(ServiceError,'scope_denied'):self.service.read_evidence(worker,self.raw)
        with self.assertRaises(ContractError):
            self.service.read_evidence(self.worker,b'{"artifact_id":"doc-acme-1","span_id":"s1","subject_id":"rita"}')

    def test_c12_hidden_missing_cutoff_and_resource_reads_are_indistinguishable(self):
        for mutation in ["allowed_subjects=ARRAY['rita']", "available_at='2099-01-01'", "resource_id='borrower-other'"]:
            with self.service.connect() as con:
                if 'resource_id' in mutation:
                    con.execute("INSERT INTO resource (tenant_id,resource_id,revision,issuer_id) VALUES ('t-a','borrower-other','1','issuer-other')")
                con.execute("UPDATE evidence SET allowed_subjects=ARRAY['alice','rita'],available_at='2026-11-01T12:00:00Z',resource_id='borrower-acme'")
                con.execute('UPDATE evidence SET '+mutation)
            for raw in [self.raw,b'{"artifact_id":"missing","span_id":"s1"}']:
                with self.assertRaisesRegex(ServiceError,'^not_found$'):self.service.read_evidence(self.worker,raw)

    def test_integrity_size_cancel_and_revocation_fail_closed(self):
        with self.service.connect() as con:con.execute("UPDATE evidence SET body='changed'")
        with self.assertRaisesRegex(ServiceError,'evidence_integrity_failed'):self.service.read_evidence(self.worker,self.raw)
        body='x'*65536
        with self.service.connect() as con:
            con.execute('UPDATE evidence SET body=%s,bytes_hash=%s',(body,'sha256:'+hashlib.sha256(body.encode()).hexdigest()))
        with self.assertRaisesRegex(ServiceError,'evidence_too_large'):self.service.read_evidence(self.worker,self.raw)
        self.service.cancel(self.worker)
        with self.assertRaisesRegex(ServiceError,'run_cancelled'):self.service.read_evidence(self.worker,self.raw)
        self.service.revoke_subject('t-a','alice')
        with self.assertRaisesRegex(ServiceError,'access_revoked'):self.service.read_evidence(self.worker,self.raw)

    def test_http_read_requires_worker_auth_and_closed_arguments(self):
        token='e'*40
        server=create_server(self.service,SyntheticTokenVerifier({hashlib.sha256(token.encode()).hexdigest():self.worker},sandbox=True))
        thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':0.05});thread.start()
        def read(token,raw):
            req=urllib.request.Request(f'http://127.0.0.1:{server.server_port}/v1/research/read',data=raw,
                headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'})
            try:
                with urllib.request.urlopen(req,timeout=5) as res:return res.status,json.load(res)
            except urllib.error.HTTPError as res:return res.code,json.load(res)
        try:
            code,result=read(token,self.raw);self.assertEqual(code,200);self.assertEqual(result['kind'],'evidence_span')
            self.assertEqual(read('wrong',self.raw)[0],401)
            self.assertEqual(read(token,b'{"artifact_id":"doc-acme-1","span_id":"s1","url":"https://example.invalid"}')[0],400)
        finally:server.shutdown();server.server_close();thread.join(5)
