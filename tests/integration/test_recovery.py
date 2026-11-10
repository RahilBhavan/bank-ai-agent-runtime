"""Builder-authored process-death schedules; require actual PostgreSQL."""
import multiprocessing
from concurrent.futures import ThreadPoolExecutor
import time
import psycopg
from bank_agent.case_service import CaseService, Worker
from bank_agent.dispatch import DurableExecutor
from .support import DatabaseFixture


def paused_executor(dsn,schema,principal,proposal,stage,pipe):
    service=CaseService(dsn,schema=schema)
    executor=DurableExecutor(service)
    worker=Worker(*principal)
    def pause():
        pipe.send('at_boundary')
        pipe.recv()
    if stage=='before_prepare':pause()
    executor.test_hooks[stage]=pause
    if stage=='before_write':service.test_hooks['execute_before_write']=pause
    if stage=='after_commit':service.test_hooks['execute_after_commit']=pause
    executor.prepare(worker,proposal['proposal_id'],proposal['action_hash'])
    executor.dispatch(worker,proposal['proposal_id'])
    pipe.send('finished')


class RecoveryTests(DatabaseFixture):
    def test_c14_commit_fence_precedes_concurrent_cancel(self):
        proposal=self.approved()
        context=multiprocessing.get_context('spawn');parent,child=context.Pipe()
        process=context.Process(target=paused_executor,args=(self.dsn,self.schema,
            ('t-a','alice','worker-1','run-1'),proposal,'before_write',child))
        process.start();child.close()
        try:
            self.assertTrue(parent.poll(20))
            self.assertEqual(parent.recv(),'at_boundary')
            executor=DurableExecutor(self.service)
            with ThreadPoolExecutor(max_workers=1) as pool:
                cancel=pool.submit(executor.cancel,self.worker,proposal['proposal_id'])
                try:
                    deadline=time.monotonic()+3
                    waiting=False
                    while time.monotonic()<deadline:
                        with psycopg.connect(self.dsn) as con:
                            waiting=con.execute("SELECT EXISTS(SELECT 1 FROM pg_stat_activity WHERE application_name=%s AND wait_event_type='Lock')",
                                ('bank_agent:'+self.schema,)).fetchone()[0]
                        if waiting:break
                        time.sleep(0.01)
                    self.assertTrue(waiting,'cancel must wait on the real case-commit security fence')
                finally:parent.send('resume')
                result=cancel.result(timeout=10)
            self.assertTrue(parent.poll(20));self.assertEqual(parent.recv(),'finished')
            process.join(10);self.assertEqual(process.exitcode,0)
            self.assertEqual(result['kind'],'committed')
            self.assertEqual(result['result'],self.service.status(self.worker,proposal['proposal_id']))
            self.assertEqual(executor.inspect(self.worker,proposal['proposal_id']),result)
            self.assertEqual(self.service.observe_counts(),dict.fromkeys(
                ['cases','actions','consumed','committed_events'],1))
        finally:
            if process.is_alive():process.kill();process.join(5)
            parent.close()

    def resume_after_observation(self,stage,cancel):
        proposal=self.approved()
        context=multiprocessing.get_context('spawn');parent,child=context.Pipe()
        process=context.Process(target=paused_executor,args=(self.dsn,self.schema,
            ('t-a','alice','worker-1','run-1'),proposal,stage,child))
        process.start();child.close()
        try:
            self.assertTrue(parent.poll(20),'worker must reach explicit boundary')
            self.assertEqual(parent.recv(),'at_boundary')
            executor=DurableExecutor(self.service)
            before=executor.inspect(self.worker,proposal['proposal_id'])
            result=(executor.cancel if cancel else executor.reconcile)(self.worker,proposal['proposal_id'])
            self.assertGreater(result['generation'],before['generation'])
            self.assertEqual(result['kind'],'denied' if cancel else 'committed')
            if cancel:self.assertEqual(result['code'],'run_cancelled')
            parent.send('resume')
            self.assertTrue(parent.poll(20),'late worker must finish')
            self.assertEqual(parent.recv(),'finished')
            process.join(10)
            self.assertEqual(process.exitcode,0)
            # A separate process returned after the newer generation was durable.
            # Its stale observation must not replace that projection or identity.
            self.assertEqual(executor.inspect(self.worker,proposal['proposal_id']),result)
            self.assertEqual(self.service.observe_counts(),dict.fromkeys(
                ['cases','actions','consumed','committed_events'],0 if cancel else 1))
        finally:
            if process.is_alive():process.kill();process.join(5)
            parent.close()

    def test_c14_cancel_before_paused_worker_executes(self):
        self.resume_after_observation('after_claim',True)

    def test_c14_late_reply_cannot_replace_reconciled_commit(self):
        self.resume_after_observation('after_reply',False)

    def kill_at(self,stage,expected_cases,expected_state):
        proposal=self.approved()
        context=multiprocessing.get_context('spawn');parent,child=context.Pipe()
        process=context.Process(target=paused_executor,args=(self.dsn,self.schema,
            ('t-a','alice','worker-1','run-1'),proposal,stage,child))
        process.start();child.close()
        try:
            self.assertTrue(parent.poll(20),'owned child must reach the named durable boundary')
            self.assertEqual(parent.recv(),'at_boundary')
            process.terminate();process.join(10)
            self.assertFalse(process.is_alive())
            self.assertEqual(process.exitcode,-15)
        finally:
            if process.is_alive():process.kill();process.join(5)
            parent.close()
        executor=DurableExecutor(self.service)
        prepared=executor.prepare(self.worker,proposal['proposal_id'],proposal['action_hash'])
        inspected=self.service.inspect(self.worker,proposal['proposal_id'])['envelope']
        self.assertEqual(prepared['action_id'],inspected['action_id'])
        self.assertEqual(prepared['idempotency_key'],inspected['idempotency_key'])
        observed=executor.reconcile(self.worker,proposal['proposal_id'])
        self.assertEqual(observed['kind'],expected_state)
        self.assertEqual(self.service.observe_counts(),dict.fromkeys(['cases','actions','consumed','committed_events'],expected_cases))
        if expected_cases:
            self.assertEqual(observed['result'],self.service.status(self.worker,proposal['proposal_id']))
        else:
            self.assertEqual(observed['result'],None)
            # Reconciliation never blindly creates an action, even after absence.
            executor.reconcile(self.worker,proposal['proposal_id'])
            self.assertEqual(self.service.observe_counts()['cases'],0)

    def test_c09_death_before_prepare(self):self.kill_at('before_prepare',0,'unknown')
    def test_c09_death_after_prepare(self):self.kill_at('after_prepare',0,'unknown')
    def test_c09_death_after_dispatch_intent(self):self.kill_at('after_claim',0,'unknown')
    def test_c09_death_in_uncommitted_case_transaction(self):self.kill_at('before_write',0,'unknown')
    def test_c09_death_after_case_commit_before_reply(self):self.kill_at('after_commit',1,'committed')
    def test_c09_death_after_reply_before_observation(self):self.kill_at('after_reply',1,'committed')
    def test_c09_death_after_observation(self):self.kill_at('after_observation',1,'committed')
