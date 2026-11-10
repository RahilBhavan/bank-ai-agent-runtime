"""Owned synthetic research service process; trusted host wiring, not an OS sandbox."""
from contextlib import contextmanager
import hashlib
import multiprocessing
import os
import re
from .case_service import CaseService, Worker
from .research_http import ResearchHTTPPort
from .service_api import create_server
from .service_auth import SyntheticTokenVerifier


@contextmanager
def owned_research_service(*,socket_dir,schema,worker,token,sandbox):
    """Owned fixture entry point: restricted role encloses child service lifetime.

    Returns only the research HTTP capability. No administrative-DSN fallback.
    """
    from .research_database import research_database_role
    with research_database_role(socket_dir=socket_dir,schema=schema,sandbox=sandbox) as dsn:
        with research_service_process(dsn=dsn,schema=schema,worker=worker,token=token,sandbox=sandbox) as port:
            yield port


def _serve(connection, dsn, schema, worker, digest):
    # Spawn target only: leave the trusted parent's environment untouched.
    # Startup/imports have already occurred; this is not isolated Python startup.
    os.environ.clear()
    server=None
    try:
        server=create_server(CaseService(dsn,schema=schema),
            SyntheticTokenVerifier({digest:worker},sandbox=True),research_only=True)
        connection.send(('ready',server.server_port))
        connection.close()
        server.serve_forever(poll_interval=0.05)
    except Exception:
        # Startup diagnostics never echo DSNs, tokens or source content.
        try:connection.send(('failed',None))
        except (OSError,EOFError):pass
    finally:
        connection.close()
        if server is not None:server.server_close()


@contextmanager
def research_service_process(*,dsn,schema,worker,token,sandbox):
    """Yield only an HTTP port; child owns DB service and exposes research routes.

    Trusted caller supplies an already migrated synthetic database. No credentials
    enter argv or model history. Same UID/environment is not hostile-code isolation.
    """
    if sandbox is not True or not isinstance(worker,Worker):
        raise ValueError('invalid_research_process_configuration')
    if not isinstance(schema,str) or not re.fullmatch('[a-z][a-z0-9_]{0,62}',schema):
        raise ValueError('invalid_research_process_configuration')
    # Reuse transport configuration parsing before creating a child.
    ResearchHTTPPort(host='127.0.0.1',port=1,token=token,sandbox=True)
    ctx=multiprocessing.get_context('spawn')
    parent,child=ctx.Pipe(duplex=False)
    process=ctx.Process(target=_serve,args=(child,dsn,schema,worker,
        hashlib.sha256(token.encode('ascii')).hexdigest()),daemon=True)
    try:
        process.start();child.close()
        if not parent.poll(10):raise OSError('research_service_startup_failed')
        try:status,port=parent.recv()
        except EOFError:raise OSError('research_service_startup_failed') from None
        if status!='ready':raise OSError('research_service_startup_failed')
        yield ResearchHTTPPort(host='127.0.0.1',port=port,token=token,sandbox=True)
    finally:
        parent.close();child.close()
        if process.pid is not None:
            if process.is_alive():process.terminate()
            process.join(5)
            if process.is_alive():process.kill();process.join(5)
            if process.is_alive():raise OSError('research_service_cleanup_failed')
            process.close()
