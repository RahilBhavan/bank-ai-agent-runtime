"""Explicit owned-sandbox operator CLI; no approval, bootstrap or retry command.

This trusted host operator is not a model tool or production identity boundary.
Every operation still uses current case-service scope and exact stored approval.
"""
import argparse
import os
from pathlib import Path
import re
from typing import Literal
import psycopg
from psycopg.conninfo import make_conninfo
from .case_service import CaseService, ServiceError, Worker
from .contracts import ClosedModel, ContractError, Identifier, Digest, _parse, canonical_json
from .dispatch import DurableExecutor, safe_code
from .strict_json import JsonBoundaryError, loads


class OperatorError(ValueError):
    pass


class OperatorContext(ClosedModel):
    tenant_id: Identifier
    subject_id: Identifier
    actor_id: Identifier
    run_id: Identifier

    def principal(self):
        return Worker(self.tenant_id,self.subject_id,self.actor_id,self.run_id)


class OperatorBase(ClosedModel):
    schema_version: Literal['dispatch-operator.v1']
    context: OperatorContext
    proposal_id: Identifier


class PrepareCommand(OperatorBase):
    operation: Literal['prepare']
    action_hash: Digest


class ExistingCommand(OperatorBase):
    operation: Literal['dispatch','inspect','reconcile','cancel']


def parse_command(raw):
    try:
        value=loads(raw)
        if not isinstance(value,dict):raise OperatorError('schema_invalid')
        return _parse(raw,PrepareCommand if value.get('operation')=='prepare' else ExistingCommand)
    except (ContractError,JsonBoundaryError) as exc:raise OperatorError(str(exc)) from exc


def owned_connection(socket_dir,schema,*,sandbox,environ):
    if sandbox is not True:raise OperatorError('sandbox_required')
    if not re.fullmatch(r'(?:test|sandbox)_[a-f0-9]{32}',schema):raise OperatorError('owned_schema_required')
    if any(name.startswith('PG') for name in environ):raise OperatorError('ambient_database_configuration_denied')
    base=Path.home()/'scratch/bank-ai-agent-runtime/build-loop'
    path=Path(socket_dir)
    if (path.parent.parent!=base or path.name!='s' or not re.fullmatch('pg-[a-f0-9]{8}',path.parent.name)
            or path.resolve()!=path):raise OperatorError('owned_socket_required')
    return make_conninfo(host=str(path),port='5432',user='postgres',dbname='postgres',
                         connect_timeout='2',sslmode='disable',password='unused_owned_sandbox_fixture')


def exit_code(result):
    if result['kind']=='denied':return 4
    if result['kind'] in ('unknown','manual_review','dispatching'):return 3
    return 0


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sandbox',action='store_true')
    parser.add_argument('--socket-dir',required=True)
    parser.add_argument('--schema',required=True)
    parser.add_argument('request',type=Path)
    args=parser.parse_args(argv)
    try:
        dsn=owned_connection(args.socket_dir,args.schema,sandbox=args.sandbox,environ=os.environ)
        try:
            with args.request.open('rb') as stream:command=parse_command(stream.read(65537))
        except OSError as exc:raise OperatorError('input_unavailable') from exc
        service=CaseService(dsn,schema=args.schema)
        executor=DurableExecutor(service);worker=command.context.principal()
        if command.operation=='prepare':
            result=executor.prepare(worker,command.proposal_id,command.action_hash)
        else:
            result=getattr(executor,command.operation)(worker,command.proposal_id)
        code=exit_code(result)
    except OperatorError as exc:result={'kind':'invalid','code':str(exc)};code=2
    except ServiceError as exc:result={'kind':'denied','code':safe_code(exc)};code=4
    except (psycopg.Error,TimeoutError,ConnectionError):result={'kind':'unknown','code':'outcome_unknown'};code=3
    except OSError:result={'kind':'unknown','code':'outcome_unknown'};code=3
    print(canonical_json(result).decode('utf-8'))
    return code


if __name__=='__main__':raise SystemExit(main())
