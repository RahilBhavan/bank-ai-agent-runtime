"""Offline policy replay/playback and scoped export from an explicit owned sandbox."""
import argparse
import json
import os
import psycopg
from pathlib import Path
from .contracts import ClosedModel,ContractError,_parse
from .strict_json import JsonBoundaryError
from .policy_replay import replay_policy
from .trace import playback
from .contracts import Identifier
from .case_service import CaseService,Worker,ServiceError


class PlaybackPacket(ClosedModel):
    prompt: str
    tool_schemas: dict[str,dict]
    model_outputs: list[str]
    tool_records: list[dict]


class ExportRequest(ClosedModel):
    tenant_id: Identifier
    subject_id: Identifier
    actor_id: Identifier
    run_id: Identifier
    trace_id: Identifier


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['policy-replay','playback','export']);parser.add_argument('input',type=Path)
    parser.add_argument('--sandbox',action='store_true');parser.add_argument('--socket-dir');parser.add_argument('--schema')
    args=parser.parse_args(argv)
    try:
        with args.input.open('rb') as stream:raw=stream.read(65537)
        if len(raw)>65536:raise ContractError('trace_input_too_large')
        if args.mode=='export':
            from .operator import owned_connection
            from .trace import TraceStore
            request=_parse(raw,ExportRequest)
            if args.socket_dir is None or args.schema is None:raise ContractError('sandbox_options_required')
            dsn=owned_connection(args.socket_dir,args.schema,sandbox=args.sandbox,environ=os.environ)
            worker=Worker(request.tenant_id,request.subject_id,request.actor_id,request.run_id)
            result=TraceStore(CaseService(dsn,schema=args.schema)).export(worker,request.trace_id)
        elif args.mode=='policy-replay':result=replay_policy(raw)
        else:
            packet=_parse(raw,PlaybackPacket)
            result=playback([v.encode('utf-8') for v in packet.model_outputs],packet.tool_records,
                prompt=packet.prompt,tool_schemas=packet.tool_schemas)
    except ServiceError:
        print(json.dumps({'kind':'denied','code':'trace_access_denied'}));return 4
    except (ContractError,JsonBoundaryError,ValueError,TypeError,KeyError,UnicodeError):
        print(json.dumps({'kind':'invalid','code':'invalid_trace_input'}));return 2
    except (OSError,psycopg.Error):
        print(json.dumps({'kind':'unavailable','code':'trace_input_unavailable'}));return 3
    print(json.dumps(result,sort_keys=True));return 0


if __name__=='__main__':raise SystemExit(main())
