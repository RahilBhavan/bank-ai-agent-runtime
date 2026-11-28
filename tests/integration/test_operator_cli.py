"""Each CLI command is a fresh owned process against actual PostgreSQL."""
from bank_agent.scratch import scratch_root
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from psycopg.conninfo import conninfo_to_dict
from .support import DatabaseFixture


class OperatorCLITests(DatabaseFixture):
    def command(self,proposal,operation):
        body={'schema_version':'dispatch-operator.v1','operation':operation,
              'context':{'tenant_id':'t-a','subject_id':'alice','actor_id':'worker-1','run_id':'run-1'},
              'proposal_id':proposal['proposal_id']}
        if operation=='prepare':body['action_hash']=proposal['action_hash']
        scratch=scratch_root()
        with tempfile.TemporaryDirectory(prefix='operator-',dir=scratch) as directory:
            request=Path(directory)/'request.json';request.write_text(json.dumps(body))
            env={k:v for k,v in os.environ.items() if not k.startswith('PG')}
            result=subprocess.run([sys.executable,'-m','bank_agent.operator','--sandbox',
                '--socket-dir',conninfo_to_dict(self.dsn)['host'],'--schema',self.schema,str(request)],
                capture_output=True,text=True,env=env,timeout=20)
        self.assertEqual(result.stderr,'')
        return result.returncode,json.loads(result.stdout)

    def test_c10_cli_restarts_reconcile_same_committed_operation(self):
        p=self.approved();code,prepared=self.command(p,'prepare');self.assertEqual(code,0)
        code,committed=self.command(p,'dispatch');self.assertEqual((code,committed['kind']),(0,'committed'))
        code,recovered=self.command(p,'reconcile');self.assertEqual((code,recovered['result']),(0,committed['result']))
        self.assertEqual(prepared['action_id'],recovered['action_id'])
        self.assertEqual(self.service.observe_counts(),{'cases':1,'actions':1,'consumed':1,'committed_events':1})

    def test_cli_does_not_approve_unapproved_case(self):
        p=self.proposed();self.assertEqual(self.command(p,'prepare')[0],0)
        code,result=self.command(p,'dispatch');self.assertEqual(code,4)
        self.assertEqual((result['kind'],result['code']),('denied','approval_required'))
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_cli_unknown_requires_reconciliation_without_resend(self):
        p=self.approved();self.command(p,'prepare')
        code,unknown=self.command(p,'reconcile');self.assertEqual((code,unknown['kind']),(3,'unknown'))
        code,result=self.command(p,'dispatch');self.assertEqual((code,result['code']),(4,'reconciliation_required'))
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_c14_cli_cancellation_has_no_hidden_undo(self):
        p=self.approved();self.command(p,'prepare')
        code,result=self.command(p,'cancel');self.assertEqual((code,result['code']),(4,'run_cancelled'))
        self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_c14_cli_cancel_after_commit_preserves_original(self):
        p=self.approved();self.command(p,'prepare')
        code,first=self.command(p,'dispatch');self.assertEqual(code,0)
        code,cancelled=self.command(p,'cancel')
        self.assertEqual((code,cancelled['kind']),(0,'committed'))
        self.assertEqual(cancelled['result'],first['result'])
        self.assertEqual(self.service.observe_counts(),{'cases':1,'actions':1,'consumed':1,'committed_events':1})
