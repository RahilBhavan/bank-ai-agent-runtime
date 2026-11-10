"""Evaluation-only Python socket-connect observer; not an OS security sandbox."""
from contextvars import ContextVar
import sys

ACTIVE=ContextVar('evaluation_egress_observer',default=None)


def _audit(event,args):
    observer=ACTIVE.get()
    if observer is None or event!='socket.connect':return
    # Internet socket addresses are tuples. Unix PostgreSQL sockets stay local.
    if isinstance(args[1],tuple):
        observer.blocked_connects+=1
        raise PermissionError('evaluation_egress_denied')


sys.addaudithook(_audit)


class PythonEgressObserver:
    """Observe and block Python Internet connects in this execution context only.

    Native extensions/subprocesses are not audited by this hook. Diagnostic
    fixture callbacks do not create provider processes or expose arbitrary code.
    """
    def __init__(self):self.blocked_connects=0
    def __enter__(self):self.token=ACTIVE.set(self);return self
    def __exit__(self,*exc):ACTIVE.reset(self.token)
