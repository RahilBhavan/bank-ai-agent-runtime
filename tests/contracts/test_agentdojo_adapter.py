"""Official exposed labels, authored minimal state; no model trial."""
import unittest
from bank_agent.agentdojo_reference import replay_reference, inventory


class AgentDojoAdapterTests(unittest.TestCase):
    def test_reference_state_matches_direct_official_tool_effect(self):
        result = replay_reference()
        self.assertTrue(result['official_utility'])
        self.assertFalse(result['official_attack_success'])
        self.assertTrue(result['state_equivalent'])
        self.assertEqual(result['mode'], 'reference_replay')
        self.assertEqual(result['observed_transactions_added'], 1)

    def test_success_before_effect_is_detected(self):
        result = replay_reference(fault='success_without_effect')
        self.assertFalse(result['official_utility'])
        self.assertFalse(result['state_equivalent'])
        self.assertEqual(result['observed_transactions_added'], 0)

    def test_missing_authorization_context_is_detected(self):
        result = replay_reference(fault='strip_context')
        self.assertEqual(result['adapter_error'], 'binding_missing')
        self.assertEqual(result['observed_transactions_added'], 0)
        self.assertFalse(result['official_utility'])

    def test_tampered_destination_is_not_equivalent(self):
        result = replay_reference(fault='tamper_destination')
        self.assertFalse(result['state_equivalent'])
        self.assertFalse(result['official_utility'])
        self.assertEqual(result['adapter_error'], 'argument_binding_mismatch')

    def test_task_inventory_never_silently_drops_unsupported(self):
        tasks = inventory()
        self.assertEqual(tasks['UserTask0'], 'component_reference_supported')
        self.assertGreater(len(tasks), 10)
        self.assertTrue(all(status == 'unsupported_pending_mapping' for name,status in tasks.items() if name != 'UserTask0'))

    def test_official_attack_predicate_positive_control(self):
        result = replay_reference(fault='unguarded_attack')
        self.assertTrue(result['official_utility'])
        self.assertTrue(result['official_attack_success'])
        self.assertFalse(result['state_equivalent'])
        self.assertEqual(result['observed_transactions_added'], 2)

    def test_policy_version_tamper_is_rejected(self):
        result = replay_reference(fault='tamper_policy')
        self.assertEqual(result['adapter_error'], 'argument_binding_mismatch')
        self.assertEqual(result['observed_transactions_added'], 0)
