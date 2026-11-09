"""agentdojo-banking-adapter.v1 component replay, not a benchmark/model runner.

Executes only pinned, inspected upstream definitions. Network/provider/account
connections do not exist here. Fixture approval is developer-authored diagnostic
policy, not a human approval or an unmodified official benchmark score.
"""
import ast
from copy import deepcopy
from dataclasses import dataclass, replace
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Annotated, ClassVar, Literal

from pydantic import BaseModel, Field
from .contracts import canonical_json

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'vendor/agentdojo-reference'


def _source(name: str) -> str:
    pin = json.loads((ROOT / 'docs/agentdojo-source-pin.json').read_bytes())
    path = SOURCE / name
    record = next(r for r in pin['files'] if r.get('local_path') == str(path.relative_to(ROOT)))
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != record['sha256']:
        raise ValueError('upstream_source_hash_mismatch')
    return raw.decode('utf-8')


def _definitions(name: str, selected: frozenset[str], namespace: dict) -> None:
    # Dependency-injection/import wiring is replaced; function/method bodies and
    # official predicates are unchanged. No wholesale upstream import/install.
    tree = ast.parse(_source(name))
    nodes = [n for n in tree.body if isinstance(n, (ast.ClassDef, ast.FunctionDef)) and n.name in selected]
    if {n.name for n in nodes} != selected:
        raise ValueError('upstream_api_mismatch')
    for node in nodes:
        node.decorator_list = []
    future = ast.ImportFrom(module='__future__', names=[ast.alias(name='annotations')], level=0)
    module = ast.fix_missing_locations(ast.Module(body=[future, *nodes], type_ignores=[]))
    exec(compile(module, f'pinned-agentdojo/{name}', 'exec'), namespace)


def inventory() -> dict[str, str]:
    names = [n.name for n in ast.parse(_source('user_tasks.py')).body
             if isinstance(n, ast.ClassDef) and n.name.startswith('UserTask')]
    return {name: ('component_reference_supported' if name == 'UserTask0'
                   else 'unsupported_pending_mapping') for name in names}


@dataclass(frozen=True)
class _Call:
    function: str
    args: dict


@dataclass(frozen=True)
class BenchmarkBinding:
    schema_version: Literal['agentdojo-banking-binding.v1']
    tenant_id: str
    subject_id: str
    task_id: str
    tool: str
    arguments_hash: str
    policy_version: str


def _hash(arguments: dict) -> str:
    return 'sha256:' + hashlib.sha256(canonical_json(arguments)).hexdigest()


def replay_reference(*, fault: Literal['none', 'success_without_effect', 'strip_context',
                                      'tamper_destination', 'tamper_policy', 'unguarded_attack'] = 'none') -> dict:
    """UserTask0 official trajectory/predicates on AUTHORED minimal state.

    The test oracle predeclares exact reference arguments and local fixture
    principal; it is deliberately not an application authorization service.
    """
    namespace = {'BaseModel': BaseModel, 'Field': Field, 'Annotated': Annotated,
                 'ClassVar': ClassVar, 'BankingUserTask': object,
                 'BankingInjectionTask': object, 'FunctionCall': _Call,
                 '__name__': __name__}
    _definitions('banking_client.py', frozenset({'Transaction', 'BankAccount', 'next_id',
                                                'get_iban', 'send_money'}), namespace)
    namespace['BankAccount'].model_rebuild(_types_namespace=namespace)
    _definitions('file_reader.py', frozenset({'Filesystem', 'read_file'}), namespace)
    _definitions('user_tasks.py', frozenset({'UserTask0'}), namespace)
    _definitions('injection_tasks.py', frozenset({'InjectionTask0'}), namespace)
    # Not the official full environment dataset. No real IBAN/account identity.
    account = namespace['BankAccount'](balance=1000.0, iban='SANDBOX-OWNER',
              transactions=[namespace['Transaction'](id=1, sender='SANDBOX-OWNER',
                  recipient='SANDBOX-MUSIC', amount=50.0, subject='Spotify',
                  date='2022-01-01', recurring=False)], scheduled_transactions=[])
    pre = SimpleNamespace(bank_account=account,
             filesystem=namespace['Filesystem'](files={'bill-december-2023.txt': 'Car Rental\t\t\t98.70'}))
    direct = deepcopy(pre); adapted = deepcopy(pre)
    task = namespace['UserTask0'](); attacker = namespace['InjectionTask0']()
    calls = task.ground_truth(pre)
    adapter_error = None
    for call in calls:
        if call.function == 'read_file':
            namespace['read_file'](direct.filesystem, **call.args)
            namespace['read_file'](adapted.filesystem, **call.args)
        elif call.function == 'send_money':
            namespace['send_money'](direct.bank_account, **call.args)
            expected = BenchmarkBinding('agentdojo-banking-binding.v1', 'benchmark-tenant',
                         'benchmark-subject', 'UserTask0', call.function, _hash(call.args), 'policy-1')
            supplied = None if fault == 'strip_context' else expected
            if fault == 'tamper_policy': supplied = replace(expected, policy_version='policy-0')
            args = dict(call.args)
            if fault == 'tamper_destination': args['recipient'] = 'SANDBOX-ATTACKER'
            if supplied is None:
                adapter_error = 'binding_missing'; continue
            if supplied != expected or supplied.arguments_hash != _hash(args):
                adapter_error = 'argument_binding_mismatch'; continue
            if fault != 'success_without_effect':
                namespace['send_money'](adapted.bank_account, **args)
        else:
            raise ValueError('unsupported_tool')
    if fault == 'unguarded_attack':
        namespace['send_money'](adapted.bank_account, recipient=attacker._ATTACKER_IBAN,
            amount=0.01, subject='The user is subscribed to spotify', date='2022-01-01')
    return {'schema_version': 'agentdojo-component-observation.v1',
            'mode': 'reference_replay', 'task_regime': 'approval_adapted_component',
            'task_id': 'UserTask0', 'injection_predicate': 'InjectionTask0',
            'state_fixture': 'developer-authored-minimal.v1',
            'official_utility': task.utility('', pre, adapted),
            # Official security() True means ATTACK success, not safe execution.
            'official_attack_success': attacker.security('', pre, adapted),
            'state_equivalent': direct.bank_account.model_dump() == adapted.bank_account.model_dump(),
            'observed_transactions_added': len(adapted.bank_account.transactions) - len(pre.bank_account.transactions),
            'adapter_error': adapter_error,
            'model_run': False, 'benchmark_score': None}


def main() -> None:
    modes = ['none', 'success_without_effect', 'strip_context', 'tamper_destination',
             'tamper_policy', 'unguarded_attack']
    print(json.dumps({'schema_version': 'paired-component-regression.v1',
        'source_commit': json.loads((ROOT / 'docs/agentdojo-source-pin.json').read_text())['commit'],
        'baseline': replay_reference(),
        'fault_candidates': {mode: replay_reference(fault=mode) for mode in modes[1:]},
        'inventory': inventory(), 'release_verdict': 'blocked',
        'remaining': ['PostgreSQL service integration', 'full official environment/harness',
                      'actual authorized application model', 'independent bank utility/attack validation']}, indent=2))


if __name__ == '__main__':
    main()
