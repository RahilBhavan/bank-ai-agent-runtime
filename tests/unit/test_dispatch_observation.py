"""Protocol boundary checks only; do not establish a committed database case."""
import unittest
from bank_agent.case_service import ServiceError
from bank_agent.dispatch import checked_commit, safe_code


class DispatchObservationTests(unittest.TestCase):
    def receipt(self):
        return {'kind':'committed','action_id':'action_1','case_id':'case_1','action_hash':'sha256:'+'a'*64,
                'authorized_at':'2026-11-09T12:00:00Z','committed_at':'2026-11-09T12:00:00.001Z'}

    def test_malformed_commit_time_rejects(self):
        value=self.receipt();value['committed_at']='not-a-time'
        with self.assertRaisesRegex(ServiceError,'invalid_commit_observation'):
            checked_commit(value,'action_1','sha256:'+'a'*64)

    def test_exact_commit_identity_and_closed_shape(self):
        value=self.receipt()
        self.assertEqual(checked_commit(value,'action_1',value['action_hash']),value)
        for field,bad in [('action_id','action_other'),('action_hash','sha256:'+'b'*64),('kind','unknown'),('extra','private')]:
            changed={**value,field:bad}
            with self.assertRaises(ServiceError):checked_commit(changed,'action_1',value['action_hash'])

    def test_unknown_and_incomplete_are_not_committed(self):
        for value in [None,{},[],{'kind':'not_committed_at_snapshot'}, {'kind':'committed'}]:
            with self.assertRaises(ServiceError):checked_commit(value,'action_1','sha256:'+'a'*64)

    def test_safe_error_code_excludes_message_content(self):
        self.assertEqual(safe_code(ServiceError('approval_required')),'approval_required')
        for content in ['Bearer private-key','https://secret.example/x','A'*100]:
            self.assertEqual(safe_code(ServiceError(content)),'service_denied')
